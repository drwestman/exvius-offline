package com.exvius.local;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Looper;
import android.util.Log;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import org.json.JSONArray;
import org.json.JSONObject;

final class RaidRanking {
    private static final boolean FUSED_PILOT = true;
    private static final String FUSED = "69980104";
    private static final String URL_STRING = "https://ffbeoffline.space/api/raid-ranking";
    private static final ScheduledExecutorService io = Executors.newSingleThreadScheduledExecutor();
    private static final LinkedHashMap<String, JSONObject> pending = new LinkedHashMap<>();
    private static final LinkedHashMap<String, JSONObject> boards = new LinkedHashMap<>();
    private static boolean scheduled;

    private static final class HttpFailure extends java.io.IOException {
        final int status;
        HttpFailure(int code) { super("Raid ranking HTTP " + code); status=code; }
    }

    private static synchronized String credential(Context ctx, String user) throws Exception {
        SharedPreferences prefs = ctx.getSharedPreferences("raid-ranking", Context.MODE_PRIVATE);
        String key = "credential/" + user;
        String token = prefs.getString(key, null);
        if (token == null) {
            token = UUID.randomUUID().toString();
            if (!prefs.edit().putString(key, token).commit()) throw new java.io.IOException("Credential save failed");
        }
        return token;
    }

    private static JSONObject request(Context ctx, String user, JSONObject match) throws Exception {
        boolean fused = match != null && FUSED.equals(match.optString("missionId"));
        return request(ctx,user,match,fused?"?fused=submit":"");
    }
    private static JSONObject request(Context ctx,String user,JSONObject match,String path) throws Exception {
        HttpURLConnection http = (HttpURLConnection)new URL(URL_STRING + path).openConnection();
        try {
            http.setConnectTimeout(3500);
            http.setReadTimeout(5000);
            http.setInstanceFollowRedirects(false);
            http.setRequestProperty("Authorization", "Bearer " + credential(ctx,user));
            if (match != null) {
                http.setRequestMethod("POST");
                http.setDoOutput(true);
                http.setRequestProperty("Content-Type","application/json");
                byte[] body = match.toString().getBytes(StandardCharsets.UTF_8);
                http.setFixedLengthStreamingMode(body.length);
                try (OutputStream out = http.getOutputStream()) { out.write(body); }
            }
            int code = http.getResponseCode();
            if (code < 200 || code >= 300) throw new HttpFailure(code);
            try (InputStream in = http.getInputStream()) {
                return new JSONObject(new String(SaveSlots.read(in, 256 * 1024),StandardCharsets.UTF_8));
            }
        } finally { http.disconnect(); }
    }

    static boolean submitted(Context ctx,String id) {
        return ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).getBoolean("submitted/"+id,false);
    }

    static String pendingGift(Context ctx,String user) {
        if(!FUSED_PILOT) return "";
        return ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).getString("gift/"+user,"");
    }
    private static String boardUser="";
    private static String claimDay="", claimStatus="unavailable";
    private static boolean claiming;
    private static String refreshResult="";
    private static long boardGeneration;

    static synchronized boolean requestRefresh(Context ctx) {
        if (!FUSED_PILOT || boardUser.isEmpty() || claiming || "pending".equals(refreshResult)) return false;
        final String user=boardUser;
        final long generation=boardGeneration;
        refreshResult="pending";
        io.execute(() -> {
            try {
                JSONObject board=pilotStandings(ctx,user);
                synchronized (RaidRanking.class) {
                    if (generation!=boardGeneration || !user.equals(boardUser)) return;
                    SharedPreferences prefs=ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE);
                    String notice="rejectionNotice/"+user;
                    boolean rejected=prefs.getBoolean(notice,false);
                    refreshResult=board.put("localUser",user).put("runRejected",rejected).toString();
                    if(rejected) prefs.edit().remove(notice).apply();
                    boards.put(user,board);
                    Log.i("RaidRanking","Manual refresh daily="+board.getJSONArray("rows").length()
                            +" best="+board.getJSONArray("season").length());
                }
            } catch(Exception e) {
                synchronized (RaidRanking.class) {
                    if (generation==boardGeneration) refreshResult="failed";
                }
                Log.w("RaidRanking","Manual refresh failed",e);
            }
        });
        return true;
    }

    static synchronized String takeRefresh() {
        String result=refreshResult;
        if (!"pending".equals(result)) refreshResult="";
        return result;
    }

    static synchronized String claimState() { return claiming ? "pending" : claimStatus; }

    private static void saveGift(Context ctx,String user,JSONObject mail) throws Exception {
        if (!ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).edit()
                .putString("gift/"+user,mail.toString()).commit())
            throw new java.io.IOException("Could not save gift receipt");
    }

    // Independent stock raid lists. A best time survives a day with no submitted clear.
    private static JSONObject pilotStandings(Context ctx,String user) throws Exception {
        JSONObject data=request(ctx,user,null,"?fused=boards");
        if (!data.optBoolean("pilot")) throw new java.io.IOException("Unexpected ranking edition");
        String player=data.getString("player");
        JSONArray daily=data.getJSONArray("daily"), season=data.getJSONArray("season");
        JSONObject board=new JSONObject().put("player",player).put("participants",daily.length());
        for (JSONArray list : new JSONArray[]{daily,season}) {
            for(int i=0;i<list.length();++i) {
                JSONObject row=list.getJSONObject(i);
                String id=row.getString("player");
                row.put("id",id);
                if (list==daily && player.equals(id)) board.put("me",row);
                if (!row.has("profile")) {
                    for (int j=0;j<season.length();++j) {
                        JSONObject best=season.getJSONObject(j);
                        if (id.equals(best.getString("player"))) {
                            row.put("leader",best.getJSONArray("party").getJSONObject(0));
                            break;
                        }
                    }
                }
            }
        }
        // If a successful POST lost its reply, recover the same grant by ID.
        JSONObject mail=data.optJSONObject("mail");
        if (mail!=null) saveGift(ctx,user,mail);
        synchronized(RaidRanking.class) {
            if(user.equals(boardUser)) {
                claimDay=data.optString("claimDay");
                claimStatus=mail!=null?"claimed":data.optBoolean("claimAvailable") && !claimDay.isEmpty()?"available":"unavailable";
            }
        }
        return board.put("rows",daily).put("season",season);
    }
    static synchronized boolean claim(Context ctx) {
        if(!FUSED_PILOT || claiming || "pending".equals(refreshResult) || !"available".equals(claimStatus) || boardUser.isEmpty()) return false;
        final String user=boardUser,day=claimDay;
        claiming=true;
        io.execute(() -> {
            String state="unavailable";
            try {
                JSONObject r=request(ctx,user,new JSONObject().put("day",day),"?fused=claim");
                if(day.equals(r.getString("day")) && r.has("mail")) {
                    saveGift(ctx,user,r.getJSONObject("mail"));
                    state="claimed";
                }
            } catch(Exception ex) {
                Log.w("RaidRanking","Daily claim unavailable",ex);
                state="retry";
            }
            synchronized(RaidRanking.class) {
                if(user.equals(boardUser) && day.equals(claimDay)) claimStatus=state;
                claiming=false;
            }
            refresh(ctx,user);
        });
        return true;
    }
    private static String activeMatch;
    private static JSONObject result;
    static synchronized String beginMatch() {
        result=null;
        activeMatch=UUID.randomUUID().toString();
        return activeMatch;
    }
    static synchronized String runLabel(Context ctx) {
        if(result==null || submitted(ctx,activeMatch)) return "";
        return String.format(java.util.Locale.US,"%.2f s / %d turns",
            result.optLong("ticks")/60.0,result.optInt("turns"));
    }
    static synchronized boolean submitRun(Context ctx) {
        if(result==null || submitted(ctx,activeMatch)) return false;
        if(!ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).edit()
                .putBoolean("submitted/"+activeMatch,true).commit()) return false;
        return submit(ctx,new JSONArray().put(result).toString());
    }

    static synchronized boolean submit(Context ctx, String committed) {
        try {
            JSONArray rows = new JSONArray(committed);
            for (int i=0; i<rows.length(); i++) {
                JSONObject row = rows.getJSONObject(i);
                String id = row.getString("matchId");
                if(FUSED.equals(row.optString("missionId"))) {
                    if(!FUSED_PILOT || acknowledged(ctx,id) || !row.optBoolean("clockComplete")) continue;
                    if(!submitted(ctx,id)) {
                        if(id.equals(activeMatch) && row.optLong("ticks")>0 && row.optInt("turns")>0)
                            result=row;
                        continue;
                    }
                }
                if (!acknowledged(ctx,id) && !ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).contains("rejected/"+id))
                    pending.put(id,row);
            }
            if (!scheduled && !pending.isEmpty()) {
                scheduled = true;
                io.execute(() -> drain(ctx));
            }
            return true;
        } catch (Exception e) { Log.w("RaidRanking","Could not read committed matches",e); return false; }
    }

    static boolean acknowledged(Context ctx, String id) {
        return ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).getBoolean("ack/" + id,false);
    }

    static boolean finished(Context ctx,String id) {
        return acknowledged(ctx,id) || ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE)
                .contains("rejected/"+id);
    }

    private static void drain(Context ctx) {
        while (true) {
            JSONObject match;
            synchronized (RaidRanking.class) {
                if (pending.isEmpty()) { scheduled=false; return; }
                match=pending.values().iterator().next();
            }
            try {
                String user=match.getString("userId");
                String id=match.getString("matchId");
                JSONObject reply=request(ctx,user,match);
                if (!id.equals(reply.getString("matchId"))) throw new java.io.IOException("Match acknowledgement mismatch");
                if (match.has("battleReplayGzipBase64")) {
                    byte[] received=android.util.Base64.decode(reply.getString("replayDigest"),android.util.Base64.NO_WRAP);
                    byte[] expected=java.security.MessageDigest.getInstance("SHA-256").digest(
                        match.getString("battleReplayGzipBase64").getBytes(StandardCharsets.US_ASCII));
                    if (!"verified".equals(reply.optString("status")) ||
                        !java.security.MessageDigest.isEqual(expected,received))
                        throw new java.io.IOException("Battle record acknowledgement mismatch");
                }
                if (!ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE).edit().putBoolean("ack/"+id,true).commit())
                    throw new java.io.IOException("Match acknowledgement save failed");
                synchronized (RaidRanking.class) { pending.remove(id); }
                refresh(ctx,user);
            } catch (Exception e) {
                if (e instanceof HttpFailure) {
                    int status=((HttpFailure)e).status;
                    if (status==400 || status==410 || status==422) {
                        String id=match.optString("matchId");
                        SharedPreferences.Editor edit=ctx.getSharedPreferences("raid-ranking",Context.MODE_PRIVATE)
                                .edit().putInt("rejected/"+id,status);
                        if(FUSED.equals(match.optString("missionId")))
                            edit.putBoolean("rejectionNotice/"+match.optString("userId"),true);
                        edit.apply();
                        synchronized (RaidRanking.class) { pending.remove(id); }
                        Log.w("RaidRanking","Match retained locally after HTTP " + status);
                        continue;
                    }
                }
                Log.w("RaidRanking","Match retained for retry",e);
                io.schedule(() -> drain(ctx),60,TimeUnit.SECONDS);
                return;
            }
        }
    }

    private static void refresh(Context ctx,String user) {
        try {
            JSONObject board=FUSED_PILOT ? pilotStandings(ctx,user) : request(ctx,user,null);
            synchronized(RaidRanking.class) { boards.put(user,board); }
        } catch(Exception e) { Log.w("RaidRanking","Standings unavailable",e); }
    }

    static String board(Context ctx,String user) {
        synchronized(RaidRanking.class) {
            boardUser=user;
            ++boardGeneration;
            refreshResult="";
            claimStatus="unavailable";
            claimDay="";
        }
        if (Looper.myLooper() == Looper.getMainLooper()) io.execute(() -> refresh(ctx,user));
        else refresh(ctx,user);
        synchronized(RaidRanking.class) {
            JSONObject board=boards.get(user);
            return board == null ? "" : board.toString();
        }
    }
}
