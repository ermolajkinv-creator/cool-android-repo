// SPDX-License-Identifier: GPL-3.0-or-later
package dev.terra.store;

import android.annotation.SuppressLint;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import org.json.*;
import java.util.concurrent.*;
import java.io.*;
import java.net.*;
import java.security.*;
import java.util.*;
import java.nio.file.*;

public final class MainActivity extends Activity {
    private static final String SITE="https://appassets.androidplatform.net";
    private static final String REPO="https://github.com/ermolajkinv-creator/cool-android-repo";
    private final ExecutorService work=Executors.newFixedThreadPool(3);
    private WebView web;
    private Index index;
    private File pending;
    private boolean foreground;
    private static final int PACKAGE_FLAGS=PackageManager.GET_SIGNATURES | (Build.VERSION.SDK_INT>=28 ? PackageManager.GET_SIGNING_CERTIFICATES : 0);
    private volatile String devices="{}", certs="{}", versions="{}";
    private final Set<String> transfers=ConcurrentHashMap.newKeySet();
    private final Set<String> cancelled=ConcurrentHashMap.newKeySet();
    private boolean hasPlay;

    @Override @SuppressLint("SetJavaScriptEnabled")
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        index=new Index(this);
        try {index.initialize();}catch(IOException e){toast("Не удалось открыть встроенный каталог");finish();return;}
        try {Class.forName("dev.terra.store.PlayInstall");hasPlay=true;}catch(ClassNotFoundException|LinkageError ignore){}
        web=new WebView(this);
        web.setBackgroundColor(0xfffafafe);
        WebSettings settings=web.getSettings();
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(true);
        settings.setSupportMultipleWindows(false);
        android.webkit.CookieManager.getInstance().setAcceptCookie(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){return true;}
            @Override public WebResourceResponse shouldInterceptRequest(WebView w, WebResourceRequest request){
                Uri uri=request.getUrl();
                String path=uri.getPath();
                boolean local=SITE.equals(uri.getScheme()+"://"+uri.getAuthority());
                if (local && path!=null) {
                    try {
                        if (path.equals("/catalog"))return new WebResourceResponse("application/json","UTF-8",index.data());
                        if (path.matches("/[\\w-]+\\.(js|html|css|svg|woff2)")) {
                            String mime=path.endsWith(".js")?"application/javascript":path.endsWith(".css")?"text/css":path.endsWith(".svg")?"image/svg+xml":path.endsWith(".woff2")?"font/woff2":"text/html";
                            return new WebResourceResponse(mime,"UTF-8",getAssets().open(path.substring(1)));
                        }
                    }catch(IOException ignored){}
                } else if (trustedIcon(uri) && !request.isForMainFrame()) return null;
                return new WebResourceResponse("text/plain","UTF-8",403,"Blocked",null,new ByteArrayInputStream(new byte[0]));
            }
        });
        web.addJavascriptInterface(new Bridge(),"Terra");
        FrameLayout root=new FrameLayout(this);
        root.addView(web);
        if(Build.VERSION.SDK_INT>=35) {
            root.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets box=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(box.left,box.top,box.right,box.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(root);
        web.loadUrl(SITE+"/index.html");
        work.execute(()->{
            File[] files=getCacheDir().listFiles();
            if(files!=null)for(File f:files)
                if(f.getName().matches("[0-9a-f]{64}\\.(part|apk)")&&System.currentTimeMillis()-f.lastModified()>86400000L) f.delete();
        });
    }
    // Icon requests may only use the configured F-Droid repository paths.
    private static final String[] ICON_PATHS = {
        "https://f-droid.org/repo/",
        "https://apt.izzysoft.de/fdroid/repo/",
        "https://guardianproject.info/fdroid/repo/",
        "https://cdn.kde.org/android/stable-releases/fdroid/repo/",
        "https://fdroid.fedilab.app/repo/",
        "https://app.futo.org/fdroid/repo/",
        "https://fdroid.mm20.de/repo/",
        "https://s2.spiritcroc.de/fdroid/repo/",
        "https://molly.im/fdroid/foss/fdroid/repo/",
        "https://mobileapp.bitwarden.com/fdroid/repo/",
        "https://app.simplex.chat/fdroid/repo/",
        "https://brave-browser-apk-release.s3.brave.com/fdroid/repo/",
        "https://fdroid.ironfoxoss.org/fdroid/repo/",
        "https://breezy-weather.github.io/fdroid-repo/fdroid/repo/",
        "https://gh.artemchep.com/keyguard-repo-fdroid/repo/",
        "https://static.cryptomator.org/android/fdroid/repo/",
        "https://fdroid.getsession.org/fdroid/repo/",
        "https://releases.threema.ch/fdroid/repo/",
        "https://pkgs.collaboraoffice.com/downloads/fdroid/repo/",
        "https://ltheinrich.de/fdroid/repo/",
        "https://repo.kuschku.de/fdroid/repo/",
        "https://fdroid.tagesschau.de/repo/",
        "https://raw.githubusercontent.com/xarantolus/fdroid/main/fdroid/repo/",
    };
    private static boolean trustedIcon(Uri u) {
        if (!"https".equals(u.getScheme()) || u.getHost()==null || u.getUserInfo()!=null) return false;
        String host = u.getHost();
        if (host.endsWith(".googleusercontent.com") || host.endsWith(".ggpht.com")) return true;
        String link = u.toString();
        for(String base: ICON_PATHS) if(link.startsWith(base)) return true;
        return false;
    }
    void event(String name,String value){
        runOnUiThread(()->{
            if(!isDestroyed()&&web!=null) web.evaluateJavascript("window.terraEvent&&window.terraEvent("+JSONObject.quote(name)+","+JSONObject.quote(value)+")",null);
        });
    }
    void toast(String msg){runOnUiThread(()->Toast.makeText(this,msg,Toast.LENGTH_LONG).show());}
    @Override protected void onResume(){
        super.onResume();foreground=true;
        if(web==null)return;
        scan();
        if(pending!=null&&getPackageManager().canRequestPackageInstalls()){
            File f=pending;pending=null;install(f);
        }
    }
    private void scan(){
        work.execute(()->{
            JSONObject codes=new JSONObject(), keys=new JSONObject(), names=new JSONObject();
            PackageManager pm=getPackageManager();
            for(PackageInfo p:pm.getInstalledPackages(PACKAGE_FLAGS)){
                try {if(p.versionName!=null)names.put(p.packageName,p.versionName);}catch(JSONException ignore){}
                try {codes.put(p.packageName,Build.VERSION.SDK_INT>=28?p.getLongVersionCode():p.versionCode);}catch(JSONException ignore){}
                try {keys.put(p.packageName,fingerprint(p));}catch(Exception ignore){}
            }
            devices=codes.toString();
            versions=names.toString();
            certs=keys.toString();
            event("versions",versions);
            event("signers",certs);
            event("installed",devices);
        });
    }
    @Override protected void onPause(){foreground=false;super.onPause();}
    @Override protected void onDestroy(){
        work.shutdownNow();cancelled.addAll(transfers);
        if(web!=null){web.removeJavascriptInterface("Terra");web.destroy();web=null;}
        super.onDestroy();
    }
    @Override public void onBackPressed(){
        if(web!=null)web.evaluateJavascript("window.goBack&&goBack()",res->{if(!"true".equals(res))finish();});
        else finish();
    }
    private void browser(String url){
        if(!url.startsWith("https://"))return;
        try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE));}
        catch(ActivityNotFoundException e){toast("Не найден браузер");}
    }
    private void online(String method,String arg){
        try {
            Class.forName("dev.terra.store.PlayInstall").getMethod(method,Activity.class,String.class).invoke(null,this,arg);
        }catch(ReflectiveOperationException|LinkageError e){
            if(method.equals("search"))PlayBridge.search(this,arg,true);
            else PlayBridge.open(this,arg,true);
        }
    }
    final class Bridge {
        @JavascriptInterface public String versions(){return versions;}
        @JavascriptInterface public String signers(){return certs;}
        @JavascriptInterface public String installed(){return devices;}
        @JavascriptInterface public int sdk(){return Build.VERSION.SDK_INT;}
        @JavascriptInterface public String abis(){return android.text.TextUtils.join(",",Build.SUPPORTED_ABIS);}
        @JavascriptInterface public boolean play(){return hasPlay;}
        @JavascriptInterface public void request(String action,String id,String source){
            if(action==null||id==null||source==null||id.length()>255||source.length()>80)return;
            runOnUiThread(()->{
                if(isDestroyed()||!foreground)return;
                if(action.equals("scan")){scan();return;}
                if(action.equals("github")){browser(REPO);return;}
                if(action.equals("refresh")){
                    work.execute(()->{
                        try {event("updated",index.update()?"new":"same");}
                        catch(SecurityException e){event("updated","signature");}
                        catch(Exception e){event("updated","offline");}
                    });
                    return;
                }
                if(action.equals("search")&&id.trim().length()>0){online("search",id);return;}
                if(!PlayBridge.validId(id))return;
                switch(action) {
                    case "open":
                        Intent intent=getPackageManager().getLaunchIntentForPackage(id);
                        try {if(intent==null)throw new ActivityNotFoundException();startActivity(intent);}
                        catch(Exception e){startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,Uri.parse("package:"+id)));}
                        break;
                    case "aurora":PlayBridge.open(MainActivity.this,id,true);break;
                    case "market":PlayBridge.open(MainActivity.this,id,false);break;
                    case "play":online("start",id);break;
                    case "website":work.execute(()->{
                        try {String url=index.lookup(id,source).getString("url");runOnUiThread(()->browser(url));}
                        catch(Exception e){toast("Нет ссылки на источник");}
                    });break;
                    case "cancel":if(transfers.contains(id))cancelled.add(id);break;
                    case "download":
                        if(transfers.add(id))work.execute(()->download(id,source));
                        break;
                }
            });
        }
    }
    private static String hex(byte[] bytes) {
        StringBuilder result=new StringBuilder();
        for(byte b:bytes) result.append(String.format(Locale.US,"%02x",b&255));
        return result.toString();
    }
    static String fingerprint(PackageInfo info)throws GeneralSecurityException {
        if(info==null)throw new SecurityException();
        android.content.pm.Signature[] signatures=Build.VERSION.SDK_INT>=28 && info.signingInfo!=null
            ? info.signingInfo.getApkContentsSigners() : info.signatures;
        if(signatures==null || signatures.length!=1)throw new SecurityException();
        return hex(MessageDigest.getInstance("SHA-256").digest(signatures[0].toByteArray()));
    }
    private void progress(String id,String state){event("progress",id+"|"+state);}
    @SuppressWarnings("deprecation")
    private void download(String id,String source) {
        File part=null;
        boolean retain=false;
        try {
            JSONObject app=index.lookup(id,source);
            String hash=app.getString("sha256");
            long len=app.getLong("bytes");
            if(len<=0 || app.optInt("minSdk")>Build.VERSION.SDK_INT || app.optInt("maxSdk", Integer.MAX_VALUE)<Build.VERSION.SDK_INT)throw new IllegalArgumentException();
            File target=ApkProvider.file(this,hash+".apk");
            MessageDigest md=MessageDigest.getInstance("SHA-256");
            if(!target.exists()){
                part=new File(getCacheDir(),hash+".part");
                long offset=part.length();
                if(offset>len){part.delete();offset=0;}
                if(getCacheDir().getUsableSpace()<len-offset+16*1024*1024)throw new IOException("space");
                if(offset<len){
                    HttpURLConnection c=Index.connect(app.getString("apk"),offset,len);
                    boolean resume=c.getResponseCode()==206;
                    try(InputStream in=c.getInputStream();FileOutputStream out=new FileOutputStream(part,resume)){
                        byte[] buf=new byte[65536];
                        int n;long read=resume?offset:0,stamp=0;
                        while((n=in.read(buf))!=-1) {
                            if(cancelled.contains(id)||Thread.currentThread().isInterrupted())throw new InterruptedIOException("cancel");
                            read+=n;
                            if(read>len)throw new SecurityException();
                            out.write(buf,0,n);
                            long now=SystemClock.elapsedRealtime();
                            if(now-stamp>250){progress(id,String.valueOf((int)(100*read/len)));stamp=now;}
                        }
                        if(read!=len)throw new EOFException();
                    }finally{c.disconnect();}
                }
            }
            progress(id,"verify");
            try(InputStream in=new FileInputStream(part==null?target:part)){
                int n;byte[] buf=new byte[65536];
                while((n=in.read(buf))!=-1)md.update(buf,0,n);
            }
            if (!hash.equals(hex(md.digest()))){
                if(part==null)target.delete();
                throw new SecurityException();
            }
            if(part!=null)Files.move(part.toPath(),target.toPath(),StandardCopyOption.REPLACE_EXISTING);
            PackageManager pm=getPackageManager();
            PackageInfo p=pm.getPackageArchiveInfo(target.getPath(),PACKAGE_FLAGS);
            if(p==null||!id.equals(p.packageName)||app.getLong("code")!=(Build.VERSION.SDK_INT>=28?p.getLongVersionCode():p.versionCode))throw new SecurityException();
            String cert=fingerprint(p);
            if(!cert.equalsIgnoreCase(app.getString("signer"))) throw new SecurityException();
            try{
                PackageInfo local=pm.getPackageInfo(id,PACKAGE_FLAGS);
                if(!cert.equals(fingerprint(local))){progress(id,"different");return;}
                long current=Build.VERSION.SDK_INT>=28?local.getLongVersionCode():local.versionCode;
                if(current>=app.getLong("code")){progress(id,"current");scan();return;}
            }catch(PackageManager.NameNotFoundException ignored){}
            if(cancelled.contains(id)) {progress(id,"cancel");return;}
            progress(id,"ready");
            runOnUiThread(()->{if(foreground&&!isDestroyed())install(target);});
        }catch(SecurityException ex){progress(id,"unsafe");}
        catch(Exception ex){
            retain=ex instanceof IOException && !cancelled.contains(id) && part!=null && part.length()>0;
            if(!cancelled.contains(id))android.util.Log.w("Terra", "Download failed: "+ex.getClass().getSimpleName());
            progress(id,cancelled.contains(id)?"cancel":"space".equals(ex.getMessage())?"space":retain?"retry":"error");
        }finally{
            if(part!=null&&!retain)part.delete();
            cancelled.remove(id);
            transfers.remove(id);
        }
    }
    private void install(File file){
        if(!file.isFile()) {toast("Открой приложение и скачай APK ещё раз.");return;}
        if(!getPackageManager().canRequestPackageInstalls()){
            new AlertDialog.Builder(this).setTitle("Разрешить установку?")
                .setMessage("Android попросит разрешить установку из Terra Store Plus. После возврата откроется системное окно подтверждения.")
                .setNegativeButton("Отмена",null).setPositiveButton("Настройки",(dialog,which)->{
                    try {
                        pending=file;
                        startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName())));
                    }catch(ActivityNotFoundException ex){pending=null;toast("Открой настройки приложений Android");}
                }).show();
            return;
        }
        Uri uri=Uri.parse("content://"+ApkProvider.HOST+"/"+file.getName());
        try {
            startActivity(new Intent(Intent.ACTION_VIEW).setDataAndType(uri,"application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
        }catch(ActivityNotFoundException|SecurityException ex){toast("Не удалось открыть установщик Android");}
    }
}
