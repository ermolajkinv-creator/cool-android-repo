// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.widget.Toast;
import java.util.regex.Pattern;

/** Only explicit user actions reach this bridge. No package may supply a destination URL. */
public final class PlayBridge {
    private PlayBridge() {}
    private static final String AURORA = "com.aurora.store";
    private static final String PLAY = "com.android.vending";
    private static final Pattern PACKAGE = Pattern.compile("[a-zA-Z][\\w]*(?:\\.[a-zA-Z][\\w]*)+");

    public static boolean validId(String id) {
        return id != null && id.length() <= 255 && PACKAGE.matcher(id).matches();
    }

    public static void open(Activity activity, String packageId, boolean preferAurora) {
        if (!validId(packageId)) {
            Toast.makeText(activity, "Проверь идентификатор приложения", Toast.LENGTH_SHORT).show();
            return;
        }
        route(activity, "details", "id", packageId, preferAurora);
    }

    public static void search(Activity activity, String query, boolean preferAurora) {
        String text = query == null ? "" : query.trim();
        if (text.isEmpty() || text.length() > 200) {
            Toast.makeText(activity, "Введи запрос до 200 символов", Toast.LENGTH_SHORT).show();
            return;
        }
        route(activity, "search", "q", text, preferAurora);
    }

    private static void route(Activity a, String path, String key, String value, boolean preferAurora) {
        Uri market = new Uri.Builder().scheme("market").authority(path)
                .appendQueryParameter(key, value).build();
        String first = preferAurora ? AURORA : PLAY;
        String next = preferAurora ? PLAY : AURORA;
        if (launch(a, market, first) || launch(a, market, next)) return;
        Uri.Builder web = Uri.parse("https://play.google.com/store/" +
                (path.equals("search") ? "search" : "apps/details")).buildUpon()
                .appendQueryParameter(key, value);
        if (path.equals("search")) web.appendQueryParameter("c", "apps");
        if (!launch(a, web.build(), null)) {
            Toast.makeText(a, "Установи Aurora Store, Google Play или браузер", Toast.LENGTH_LONG).show();
        }
    }

    private static boolean launch(Activity a, Uri target, String client) {
        try {
            a.startActivity(new Intent(Intent.ACTION_VIEW, target).setPackage(client));
            return true;
        } catch (ActivityNotFoundException | SecurityException unavailable) {
            return false;
        }
    }
}
