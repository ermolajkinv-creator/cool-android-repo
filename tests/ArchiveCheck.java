package dev.terra.store.qa;
import android.app.*;
import android.content.Context;
import android.content.pm.*;
import android.os.Bundle;
import java.io.*;
import java.util.concurrent.*;
import org.json.JSONObject;
import java.security.*;

public class ArchiveCheck extends Instrumentation {
    public void onCreate(Bundle b){super.onCreate(b);start();}
    public void onStart(){
        Bundle report=new Bundle(); int status=Activity.RESULT_CANCELED;
        try {
            Context c=getTargetContext();
            Class<?> type=Class.forName("dev.terra.store.Index",true,c.getClassLoader());
            java.lang.reflect.Constructor<?> constructor=type.getDeclaredConstructor(Context.class);
            constructor.setAccessible(true);
            Object index=constructor.newInstance(c);
            java.lang.reflect.Method init=type.getDeclaredMethod("initialize"),lookup=type.getDeclaredMethod("lookup",String.class,String.class);
            init.setAccessible(true);lookup.setAccessible(true);
            init.invoke(index);
            JSONObject v=(JSONObject)lookup.invoke(index,"com.aurora.store","F-Droid");
            File apk=File.createTempFile("verified-", ".apk", c.getCacheDir());
            try {
                MessageDigest md=MessageDigest.getInstance("SHA-256");
                try(InputStream in=getContext().getAssets().open("sample.bin");OutputStream out=new FileOutputStream(apk)){
                    byte[] buf=new byte[65536];int n;
                    while((n=in.read(buf))!=-1){md.update(buf,0,n);out.write(buf,0,n);}
                }
                StringBuilder hex=new StringBuilder();for(byte b:md.digest())hex.append(String.format("%02x",b&255));
                if(!hex.toString().equals(v.getString("sha256"))||apk.length()!=v.getLong("bytes"))throw new SecurityException("checksum");
                PackageInfo info=c.getPackageManager().getPackageArchiveInfo(apk.getPath(),PackageManager.GET_SIGNATURES|(android.os.Build.VERSION.SDK_INT>=28?PackageManager.GET_SIGNING_CERTIFICATES:0));
                if(info==null || !info.packageName.equals("com.aurora.store")||info.versionCode!=v.getLong("code"))throw new SecurityException("package");
                java.lang.reflect.Method cert=Class.forName("dev.terra.store.MainActivity",false,c.getClassLoader()).getDeclaredMethod("fingerprint",PackageInfo.class);
                cert.setAccessible(true);
                if(!v.getString("signer").equals(cert.invoke(null,info)))throw new SecurityException("signer");
                report.putString("verified",info.packageName+" "+info.versionName+" "+apk.length());
            }finally{apk.delete();}
            status=Activity.RESULT_OK;
            for(String value:new String[]{"https://f-droid.org/repo/entry.jar","https://raw.githubusercontent.com/ermolajkinv-creator/cool-android-repo/main/catalog/terra.sig"}){
                try{
                    java.net.URL u=new java.net.URL(value);
                    java.net.HttpURLConnection conn=(java.net.HttpURLConnection)u.openConnection();
                    conn.setConnectTimeout(6000);conn.setReadTimeout(6000);
                    report.putString(u.getHost(),String.valueOf(conn.getResponseCode()));conn.disconnect();
                }catch(Exception e){report.putString(value,e.getClass().getName()+": "+e.getMessage());}
            }
        } catch(Throwable ex){
            report.putString("error",android.util.Log.getStackTraceString(ex));
        } finally {finish(status,report);}
    }
}
