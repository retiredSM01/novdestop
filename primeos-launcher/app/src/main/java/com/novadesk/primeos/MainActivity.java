package com.novadesk.primeos;

import android.app.Activity;
import android.app.ActivityOptions;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Point;
import android.graphics.Rect;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.Drawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.view.inputmethod.InputMethodManager;
import android.content.Context;
import android.widget.Button;
import android.widget.EditText;
import android.widget.GridLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.text.DateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.Date;
import java.util.List;
import java.util.Locale;

/** Independent NovaDesk HOME launcher for PrimeOS. */
public class MainActivity extends Activity {
    private final List<LauncherApp> installedApps = new ArrayList<>();
    private final Handler handler = new Handler();
    private Runnable clockTick;
    private LinearLayout root;
    private GridLayout appGrid;
    private EditText searchBox;
    private TextView modeStatus;
    private TextView clockText;
    private TextView homeStatus;
    private int launchOffset = 0;
    private boolean freeformSupported;

    private static class LauncherApp {
        final String label;
        final String packageName;
        final Drawable icon;
        LauncherApp(String label, String packageName, Drawable icon) {
            this.label = label;
            this.packageName = packageName;
            this.icon = icon;
        }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        Window window = getWindow();
        window.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        window.setStatusBarColor(Color.rgb(17, 39, 68));
        window.setNavigationBarColor(Color.rgb(13, 30, 52));
        freeformSupported = Build.VERSION.SDK_INT >= 24
                && getPackageManager().hasSystemFeature(PackageManager.FEATURE_FREEFORM_WINDOW_MANAGEMENT);
        buildDesktop();
        loadApps();
        updateHomeStatus();
        startClock();
    }

    @Override protected void onResume() {
        super.onResume();
        if (root != null) {
            loadApps();
            updateHomeStatus();
            updateModeStatus();
        }
    }

    @Override protected void onDestroy() {
        super.onDestroy();
        if (clockTick != null) handler.removeCallbacks(clockTick);
    }

    private int dp(float value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private GradientDrawable rounded(int color, int radiusDp, int strokeColor) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(radiusDp));
        if (strokeColor != 0) d.setStroke(dp(1), strokeColor);
        return d;
    }

    private TextView text(String value, float size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextSize(size);
        t.setTextColor(color);
        if (bold) t.setTypeface(null, android.graphics.Typeface.BOLD);
        t.setGravity(Gravity.CENTER_VERTICAL);
        return t;
    }

    private Button actionButton(String value) {
        Button b = new Button(this);
        b.setText(value);
        b.setTextSize(12);
        b.setTextColor(Color.WHITE);
        b.setAllCaps(false);
        b.setBackground(rounded(Color.rgb(43, 88, 143), 16, Color.rgb(89, 137, 194)));
        b.setPadding(dp(12), 0, dp(12), 0);
        return b;
    }

    private void buildDesktop() {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(18), dp(14), dp(18), dp(8));
        GradientDrawable wallpaper = new GradientDrawable(
                GradientDrawable.Orientation.TL_BR,
                new int[]{Color.rgb(27, 67, 111), Color.rgb(27, 103, 146), Color.rgb(18, 40, 75)});
        root.setBackground(wallpaper);

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setOrientation(LinearLayout.HORIZONTAL);
        TextView logo = text("▦", 28, Color.WHITE, true);
        header.addView(logo, new LinearLayout.LayoutParams(dp(42), dp(46)));
        LinearLayout titleColumn = new LinearLayout(this);
        titleColumn.setOrientation(LinearLayout.VERTICAL);
        titleColumn.addView(text("NovaDesk", 21, Color.WHITE, true));
        titleColumn.addView(text("Your PrimeOS desktop", 11, Color.rgb(205, 222, 242), false));
        header.addView(titleColumn, new LinearLayout.LayoutParams(0, -2, 1));
        clockText = text("", 14, Color.WHITE, true);
        clockText.setGravity(Gravity.RIGHT | Gravity.CENTER_VERTICAL);
        header.addView(clockText);
        root.addView(header, new LinearLayout.LayoutParams(-1, dp(54)));

        searchBox = new EditText(this);
        searchBox.setSingleLine(true);
        searchBox.setTextSize(14);
        searchBox.setTextColor(Color.WHITE);
        searchBox.setHintTextColor(Color.rgb(211, 224, 241));
        searchBox.setHint("⌕   Search installed apps");
        searchBox.setPadding(dp(16), 0, dp(16), 0);
        searchBox.setBackground(rounded(0x5530415E, 22, 0x557FA9D4));
        LinearLayout.LayoutParams searchParams = new LinearLayout.LayoutParams(-1, dp(46));
        searchParams.topMargin = dp(12);
        root.addView(searchBox, searchParams);

        LinearLayout statusCard = new LinearLayout(this);
        statusCard.setOrientation(LinearLayout.VERTICAL);
        statusCard.setPadding(dp(14), dp(9), dp(14), dp(9));
        statusCard.setBackground(rounded(0x44304765, 14, 0x557FA9D4));
        modeStatus = text("", 12, Color.WHITE, true);
        homeStatus = text("", 11, Color.rgb(215, 229, 245), false);
        statusCard.addView(modeStatus);
        statusCard.addView(homeStatus);
        LinearLayout.LayoutParams statusParams = new LinearLayout.LayoutParams(-1, -2);
        statusParams.topMargin = dp(10);
        root.addView(statusCard, statusParams);

        LinearLayout section = new LinearLayout(this);
        section.setGravity(Gravity.CENTER_VERTICAL);
        section.setPadding(dp(2), dp(10), dp(2), dp(5));
        section.addView(text("Installed apps", 16, Color.WHITE, true),
                new LinearLayout.LayoutParams(0, dp(34), 1));
        Button refresh = actionButton("↻ Refresh");
        refresh.setOnClickListener(v -> loadApps());
        section.addView(refresh, new LinearLayout.LayoutParams(-2, dp(38)));
        root.addView(section);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(false);
        appGrid = new GridLayout(this);
        appGrid.setColumnCount(getResources().getConfiguration().screenWidthDp >= 700 ? 6 : 4);
        appGrid.setUseDefaultMargins(false);
        appGrid.setPadding(dp(2), dp(4), dp(2), dp(8));
        scroll.addView(appGrid, new ScrollView.LayoutParams(-1, -2));
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        LinearLayout taskbar = new LinearLayout(this);
        taskbar.setGravity(Gravity.CENTER_VERTICAL);
        taskbar.setOrientation(LinearLayout.HORIZONTAL);
        taskbar.setPadding(dp(10), dp(5), dp(10), dp(5));
        taskbar.setBackground(rounded(0xDD102746, 18, 0x667FA9D4));
        Button start = actionButton("⊞  Start");
        start.setOnClickListener(v -> {
            searchBox.setText("");
            searchBox.requestFocus();
            ((InputMethodManager) getSystemService(INPUT_METHOD_SERVICE))
                    .showSoftInput(searchBox, InputMethodManager.SHOW_IMPLICIT);
        });
        taskbar.addView(start, new LinearLayout.LayoutParams(0, dp(42), 1));
        Button setHome = actionButton("Set as Home");
        setHome.setOnClickListener(v -> openHomeSettings());
        LinearLayout.LayoutParams homeParams = new LinearLayout.LayoutParams(0, dp(42), 1);
        homeParams.leftMargin = dp(8);
        taskbar.addView(setHome, homeParams);
        Button settings = actionButton("⚙");
        settings.setOnClickListener(v -> {
            try { startActivity(new Intent(Settings.ACTION_SETTINGS)); }
            catch (ActivityNotFoundException e) { toast("Settings is not available."); }
        });
        LinearLayout.LayoutParams settingsParams = new LinearLayout.LayoutParams(dp(54), dp(42));
        settingsParams.leftMargin = dp(8);
        taskbar.addView(settings, settingsParams);
        LinearLayout.LayoutParams taskbarParams = new LinearLayout.LayoutParams(-1, dp(54));
        taskbarParams.topMargin = dp(8);
        root.addView(taskbar, taskbarParams);

        TextView foot = text("Tap an app to launch it. Window placement is controlled by PrimeOS.", 10,
                Color.rgb(208, 224, 243), false);
        foot.setGravity(Gravity.CENTER);
        root.addView(foot, new LinearLayout.LayoutParams(-1, dp(25)));

        setContentView(root);
        searchBox.addTextChangedListener(new android.text.TextWatcher() {
            @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            @Override public void onTextChanged(CharSequence s, int start, int before, int count) {
                renderApps(s.toString());
            }
            @Override public void afterTextChanged(android.text.Editable e) {}
        });
        updateModeStatus();
    }

    private void startClock() {
        clockTick = new Runnable() {
            @Override public void run() {
                if (clockText != null) {
                    clockText.setText(DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT,
                            Locale.getDefault()).format(new Date()));
                }
                handler.postDelayed(this, 30000);
            }
        };
        handler.post(clockTick);
    }

    private void updateModeStatus() {
        if (modeStatus == null) return;
        if (freeformSupported) {
            modeStatus.setText("● PrimeOS reports freeform window support");
            modeStatus.setTextColor(Color.rgb(186, 255, 211));
        } else {
            modeStatus.setText("● PrimeOS does not expose freeform window support to this app");
            modeStatus.setTextColor(Color.rgb(255, 220, 170));
        }
    }

    private void updateHomeStatus() {
        if (homeStatus == null) return;
        String current;
        try {
            Intent home = new Intent(Intent.ACTION_MAIN);
            home.addCategory(Intent.CATEGORY_HOME);
            ResolveInfo resolved = getPackageManager().resolveActivity(home, PackageManager.MATCH_DEFAULT_ONLY);
            current = (resolved != null && resolved.activityInfo != null
                    && getPackageName().equals(resolved.activityInfo.packageName))
                    ? "NovaDesk is your current Home app."
                    : "PrimeOS Home is still the default. Use Set as Home to change it.";
        } catch (Exception ignored) {
            current = "NovaDesk is available as a separate app.";
        }
        homeStatus.setText(current);
    }

    private void openHomeSettings() {
        try {
            startActivity(new Intent(Settings.ACTION_HOME_SETTINGS));
        } catch (ActivityNotFoundException e) {
            try { startActivity(new Intent(Settings.ACTION_SETTINGS)); }
            catch (ActivityNotFoundException ignored) {
                toast("Choose Default apps → Home app in PrimeOS Settings.");
            }
        }
    }

    private void loadApps() {
        installedApps.clear();
        Intent query = new Intent(Intent.ACTION_MAIN, null);
        query.addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> launchables;
        try {
            launchables = getPackageManager().queryIntentActivities(query, 0);
        } catch (Exception e) {
            launchables = Collections.emptyList();
        }
        for (ResolveInfo info : launchables) {
            if (info.activityInfo == null) continue;
            String pkg = info.activityInfo.packageName;
            if (getPackageName().equals(pkg)) continue;
            try {
                installedApps.add(new LauncherApp(String.valueOf(info.loadLabel(getPackageManager())),
                        pkg, info.loadIcon(getPackageManager())));
            } catch (Exception ignored) {}
        }
        Collections.sort(installedApps, new Comparator<LauncherApp>() {
            @Override public int compare(LauncherApp a, LauncherApp b) {
                return a.label.compareToIgnoreCase(b.label);
            }
        });
        renderApps(searchBox == null ? "" : searchBox.getText().toString());
    }

    private void renderApps(String filter) {
        if (appGrid == null) return;
        appGrid.removeAllViews();
        int width = getResources().getConfiguration().screenWidthDp;
        int columns = width >= 850 ? 7 : (width >= 600 ? 6 : 4);
        appGrid.setColumnCount(columns);
        String q = filter == null ? "" : filter.trim().toLowerCase(Locale.ROOT);
        List<LauncherApp> visible = new ArrayList<>();
        for (LauncherApp app : installedApps) {
            if (q.isEmpty() || app.label.toLowerCase(Locale.ROOT).contains(q)
                    || app.packageName.toLowerCase(Locale.ROOT).contains(q)) visible.add(app);
        }
        if (visible.isEmpty()) {
            TextView empty = text(installedApps.isEmpty()
                    ? "No launchable apps found. Tap Refresh or check PrimeOS app visibility."
                    : "No apps match your search.", 13, Color.WHITE, false);
            empty.setGravity(Gravity.CENTER);
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams(
                    GridLayout.spec(0), GridLayout.spec(0, columns));
            lp.width = 0;
            lp.height = dp(110);
            appGrid.addView(empty, lp);
            return;
        }
        for (int i = 0; i < visible.size(); i++) {
            final LauncherApp app = visible.get(i);
            int row = i / columns, col = i % columns;
            LinearLayout tile = new LinearLayout(this);
            tile.setOrientation(LinearLayout.VERTICAL);
            tile.setGravity(Gravity.CENTER);
            tile.setPadding(dp(4), dp(7), dp(4), dp(7));
            tile.setBackground(rounded(0x332F5D89, 15, 0x227FA9D4));
            ImageView image = new ImageView(this);
            image.setImageDrawable(app.icon);
            image.setScaleType(ImageView.ScaleType.FIT_CENTER);
            tile.addView(image, new LinearLayout.LayoutParams(dp(42), dp(42)));
            TextView label = text(app.label, 11, Color.WHITE, false);
            label.setGravity(Gravity.CENTER);
            label.setMaxLines(2);
            label.setEllipsize(android.text.TextUtils.TruncateAt.END);
            LinearLayout.LayoutParams labelParams = new LinearLayout.LayoutParams(-1, dp(34));
            labelParams.topMargin = dp(5);
            tile.addView(label, labelParams);
            tile.setOnClickListener(v -> launchApp(app));
            tile.setOnLongClickListener(v -> {
                toast(app.label + "  •  " + app.packageName);
                return true;
            });
            GridLayout.LayoutParams params = new GridLayout.LayoutParams(
                    GridLayout.spec(row), GridLayout.spec(col, 1f));
            params.width = 0;
            params.height = dp(105);
            params.setMargins(dp(4), dp(4), dp(4), dp(4));
            appGrid.addView(tile, params);
        }
    }

    private void launchApp(LauncherApp app) {
        Intent intent = getPackageManager().getLaunchIntentForPackage(app.packageName);
        if (intent == null) {
            toast("Android did not provide a launch action for " + app.label);
            return;
        }
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            if (Build.VERSION.SDK_INT >= 24 && freeformSupported) {
                Point size = new Point();
                getWindowManager().getDefaultDisplay().getRealSize(size);
                int w = Math.min(size.x - dp(24), Math.max(dp(360), (int) (size.x * 0.70f)));
                int h = Math.min(size.y - dp(24), Math.max(dp(280), (int) (size.y * 0.72f)));
                int maxLeft = Math.max(dp(8), size.x - w - dp(8));
                int maxTop = Math.max(dp(8), size.y - h - dp(8));
                int left = (launchOffset * dp(28)) % maxLeft;
                int top = (launchOffset * dp(22)) % maxTop;
                launchOffset = (launchOffset + 1) % 6;
                ActivityOptions options = ActivityOptions.makeBasic();
                options.setLaunchBounds(new Rect(left, top, left + w, top + h));
                startActivity(intent, options.toBundle());
            } else {
                startActivity(intent);
                if (!freeformSupported) {
                    toast("PrimeOS opened the app normally because freeform mode isn't available.");
                }
            }
        } catch (ActivityNotFoundException | SecurityException e) {
            toast("Could not open " + app.label + ".");
        } catch (RuntimeException e) {
            try { startActivity(intent); }
            catch (Exception ignored) { toast("PrimeOS could not launch " + app.label + "."); }
        }
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show();
    }
}
