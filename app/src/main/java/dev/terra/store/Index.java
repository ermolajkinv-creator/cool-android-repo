package dev.terra.store;

import android.content.*;
import android.content.pm.*;
import android.util.JsonReader;
import org.json.*;
import java.util.zip.GZIPInputStream;
import java.util.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.cert.CertificateFactory;
import java.security.cert.Certificate;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

/** The APK embeds a trusted snapshot. Remote replacements must be signed by its own signer. */
final class Index {
    private static final String ROOT="https://raw.githubusercontent.com/ermolajkinv-creator/cool-android-repo/main/catalog/plus/";
    final Context ctx;
    final File saved;
    private volatile long version;
    private volatile boolean useSaved;
    Index(Context ctx) {
        this.ctx=ctx;
        this.saved=new File(ctx.getFilesDir(),"index.gz");
    }
    private InputStream builtin() throws IOException {return ctx.getAssets().open("terra.json.gz");}
    InputStream data() throws IOException {
        return new GZIPInputStream(useSaved?new FileInputStream(saved):builtin(),65536);
    }
    private static long revision(InputStream zipped)throws IOException{
        try (JsonReader j=new JsonReader(new InputStreamReader(new GZIPInputStream(zipped),StandardCharsets.UTF_8))) {
            j.beginObject();
            if (!j.nextName().equals("schema")||j.nextInt()!=1||!j.nextName().equals("revision")) throw new IOException();
            return j.nextLong();
        }
    }
    void initialize() throws IOException {
        version=revision(builtin());
        if(saved.isFile()){
            try {
                long n=revision(new FileInputStream(saved));
                if (n>version){version=n;useSaved=true;}
            }catch(IOException|RuntimeException ignored){}
        }
    }
    static HttpURLConnection connect(String link) throws IOException {
        return connect(link,0,0);
    }
    static HttpURLConnection connect(String link,long offset,long total) throws IOException {
        for(int i=0;i<6;i++) {
            URL url=new URL(link);
            if(!url.getProtocol().equals("https")||url.getUserInfo()!=null)throw new IOException();
            HttpURLConnection c=(HttpURLConnection)url.openConnection();
            c.setInstanceFollowRedirects(false);
            c.setConnectTimeout(15000);
            c.setReadTimeout(30000);
            c.setRequestProperty("User-Agent","TerraStorePlus/1.2 (Android)");
            c.setRequestProperty("Accept-Encoding","identity");
            if(offset>0)c.setRequestProperty("Range","bytes="+offset+"-");
            int status=c.getResponseCode();
            if(offset>0&&status==206){
                String expected="bytes "+offset+"-"+(total-1)+"/"+total;
                if(expected.equals(c.getHeaderField("Content-Range")))return c;
                c.disconnect();
                throw new SecurityException("Invalid range");
            }
            if(offset>0&&status==416){
                c.disconnect();
                return connect(link);
            }
            if(status==200)return c;
            String next=c.getHeaderField("Location");
            c.disconnect();
            if(status<300||status>=400||next==null)throw new IOException("HTTP "+status);
            link=new URL(url,next).toString();
        }
        throw new IOException();
    }
    private static byte[] read(String url,int max)throws IOException {
        HttpURLConnection c=connect(url);
        try(InputStream in=c.getInputStream();ByteArrayOutputStream bytes=new ByteArrayOutputStream()){
            byte[] buf=new byte[32768];int n;
            while((n=in.read(buf))!=-1) {
                if(bytes.size()+n>max)throw new IOException();
                bytes.write(buf,0,n);
            }
            return bytes.toByteArray();
        }finally{c.disconnect();}
    }
    @SuppressWarnings("deprecation")
    synchronized boolean update()throws Exception{
        byte[] sig=read(ROOT+"terra.sig",2048);
        byte[] packed=read(ROOT+"terra.json.gz",12*1024*1024);
        PackageInfo info=ctx.getPackageManager().getPackageInfo(ctx.getPackageName(),PackageManager.GET_SIGNATURES);
        Certificate cert=CertificateFactory.getInstance("X.509").generateCertificate(new ByteArrayInputStream(info.signatures[0].toByteArray()));
        java.security.Signature verify=java.security.Signature.getInstance("SHA256withRSA");
        verify.initVerify(cert);
        verify.update(packed);
        if(!verify.verify(sig)) throw new SecurityException();
        long rev=revision(new ByteArrayInputStream(packed));
        if(rev<=version)return false;
        File tmp=new File(ctx.getFilesDir(),"index.tmp");
        Files.write(tmp.toPath(),packed);
        Files.move(tmp.toPath(),saved.toPath(),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
        version=rev;
        useSaved=true;
        return true;
    }
    // The bridge accepts only the package and repository. No arbitrary download URLs from JavaScript.
    JSONObject lookup(String id,String source)throws Exception{
        try(JsonReader j=new JsonReader(new InputStreamReader(data(),StandardCharsets.UTF_8))){
            j.beginObject();
            while(j.hasNext()){
                if(!j.nextName().equals("apps")){j.skipValue();continue;}
                j.beginArray();
                while(j.hasNext()){
                    j.beginObject();
                    boolean match=false;
                    while(j.hasNext()){
                        String key=j.nextName();
                        if(key.equals("id"))match=id.equals(j.nextString());
                        else if(match&&key.equals("variants")){
                            j.beginArray();
                            while(j.hasNext()){
                                j.beginObject();
                                JSONObject result=new JSONObject();
                                while(j.hasNext())result.put(j.nextName(),j.nextString());
                                j.endObject();
                                if(source.equals(result.getString("source")))return result;
                            }
                            j.endArray();
                        }else j.skipValue();
                    }
                    j.endObject();
                }
                break;
            }
        }
        throw new IOException("Not found");
    }
}
