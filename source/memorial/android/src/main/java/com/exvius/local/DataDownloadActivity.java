package com.exvius.local;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

/** Checks for and applies updates before entering the game. */
public final class DataDownloadActivity extends Activity implements DataUpdates.Progress {
    private TextView status;
    private ProgressBar progress;
    private Button retry, playOffline;
    private boolean repairAssets;
    private boolean appReady, resumed, installerPrompted;
    private boolean awaitingInstallerPermission;
    private volatile int displayAttempt;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        installerPrompted = state != null && state.getBoolean("installerPrompted");
        awaitingInstallerPermission = state != null && state.getBoolean("awaitingInstallerPermission");
        if (DataUpdates.gameOpened()) {
            if (DataUpdates.ready(this)) openGame();
            else {
                showDownloadPage();
                status.setText("Fully close Exvius and reopen it to finish installing game data.");
                progress.setIndeterminate(false);
            }
            return;
        }
        repairAssets = DataUpdates.clientAssetsMissing(this);
        showDownloadPage();
        if (DataUpdates.ready(this)) status.setText("Checking for updates...");
        DataUpdates.prepare(this, this, repairAssets);
    }

    private void showDownloadPage() {
        if (status != null) return;
        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setGravity(Gravity.CENTER);
        int padding = (int) (24 * getResources().getDisplayMetrics().density);
        page.setPadding(padding, padding, padding, padding);
        TextView title = new TextView(this);
        title.setText("Exvius Offline");
        title.setTextSize(28);
        title.setGravity(Gravity.CENTER);
        page.addView(title);
        status = new TextView(this);
        status.setText("Preparing the complete game data download.\nAfter setup, you can play offline.");
        status.setTextSize(17);
        status.setGravity(Gravity.CENTER);
        status.setPadding(0, padding, 0, padding);
        page.addView(status);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setMax(1000);
        page.addView(progress, new LinearLayout.LayoutParams(-1, -2));
        retry = new Button(this);
        retry.setText("Retry");
        retry.setVisibility(View.GONE);
        retry.setOnClickListener(view -> {
            if (appReady) {
                requestInstall();
                return;
            }
            displayAttempt++;
            retry.setVisibility(View.GONE);
            playOffline.setVisibility(View.GONE);
            status.setText("Checking for game data...");
            DataUpdates.retry(this, this, repairAssets);
        });
        page.addView(retry);
        playOffline = new Button(this);
        playOffline.setText("Play offline");
        playOffline.setVisibility(View.GONE);
        playOffline.setOnClickListener(view -> {
            if (!repairAssets && DataUpdates.ready(this)) openGame();
        });
        page.addView(playOffline);
        setContentView(page);
    }

    private void openGame() {
        try {
            GameAssets.attach(getApplicationContext());
        } catch (IllegalStateException error) {
            android.util.Log.e("ExviusUpdates", "Could not open downloaded client assets", error);
            repairAssets = true;
            showDownloadPage();
            failed("The game assets could not be opened. Connect to the internet and tap Retry to repair them.");
            return;
        }
        Intent game = new Intent();
        game.setClassName(getPackageName(), "com.square_enix.android_googleplay.FFBEWW.Lapis");
        startActivity(game);
        finish();
    }
    @Override public void onDestroy() {
        DataUpdates.detach(this);
        super.onDestroy();
    }
    @Override public void onResume() {
        super.onResume();
        resumed = true;
        promptForInstall();
    }
    @Override public void onPause() {
        resumed = false;
        super.onPause();
    }
    @Override protected void onSaveInstanceState(Bundle state) {
        state.putBoolean("installerPrompted", installerPrompted);
        state.putBoolean("awaitingInstallerPermission", awaitingInstallerPermission);
        super.onSaveInstanceState(state);
    }

    private void promptForInstall() {
        if (!appReady || !resumed || isFinishing() || isDestroyed()) return;
        if (awaitingInstallerPermission) {
            awaitingInstallerPermission = false;
            if (android.os.Build.VERSION.SDK_INT >= 26 && getPackageManager().canRequestPackageInstalls())
                requestInstall();
            return;
        }
        if (installerPrompted) return;
        requestInstall();
    }
    private void requestInstall() {
        installerPrompted = true;
        try {
            awaitingInstallerPermission = DataUpdates.openInstaller(this);
        } catch (Exception error) {
            failed("Android could not open the app installer. Please retry.");
        }
    }
    private void showOfflineOption() {
        playOffline.setVisibility(!repairAssets && DataUpdates.ready(this) ? View.VISIBLE : View.GONE);
    }
    private boolean showingAttempt(int attempt) {
        return !isFinishing() && !isDestroyed() && attempt == displayAttempt;
    }

    @Override public void update(String message, long done, long total, boolean retryAvailable) {
        int attempt = displayAttempt;
        runOnUiThread(() -> {
            if (!showingAttempt(attempt)) return;
            status.setText(message);
            retry.setVisibility(retryAvailable ? View.VISIBLE : View.GONE);
            progress.setIndeterminate(total <= 0);
            if (total > 0) progress.setProgress((int) Math.min(1000, done * 1000 / total));
        });
    }
    @Override public void complete() {
        int attempt = displayAttempt;
        runOnUiThread(() -> { if (showingAttempt(attempt)) openGame(); });
    }
    @Override public void appReady() {
        int attempt = displayAttempt;
        runOnUiThread(() -> {
            if (!showingAttempt(attempt)) return;
            appReady = true;
            status.setText("App update ready. Install it, then reopen Exvius.");
            progress.setIndeterminate(false);
            retry.setText("Install app update");
            retry.setVisibility(View.VISIBLE);
            showOfflineOption();
            promptForInstall();
        });
    }
    @Override public void failed(String message) {
        int attempt = displayAttempt;
        runOnUiThread(() -> {
            if (!showingAttempt(attempt)) return;
            appReady = false;
            status.setText(message);
            progress.setIndeterminate(false);
            retry.setText("Retry");
            retry.setVisibility(View.VISIBLE);
            showOfflineOption();
        });
    }
}
