package dev.terra.store;

import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import java.io.*;

/** Only a single immutable, already verified APK may be shared via a temporary read grant. */
public final class ApkProvider extends ContentProvider {
    static final String HOST = "dev.terra.store.plus.apk";
    static File file(Context c, String name) {
        if (name == null || !name.matches("[0-9a-f]{64}\\.apk")) throw new IllegalArgumentException();
        return new File(c.getCacheDir(), name);
    }
    private File resolve(Uri uri) {
        if (!HOST.equals(uri.getAuthority()) || uri.getPathSegments().size()!=1) throw new IllegalArgumentException();
        return file(getContext(),uri.getLastPathSegment());
    }
    public boolean onCreate(){return true;}
    public String getType(Uri uri){resolve(uri);return "application/vnd.android.package-archive";}
    public ParcelFileDescriptor openFile(Uri uri,String mode) throws FileNotFoundException {
        if (!"r".equals(mode)) throw new FileNotFoundException();
        return ParcelFileDescriptor.open(resolve(uri),ParcelFileDescriptor.MODE_READ_ONLY);
    }
    public Cursor query(Uri uri,String[] fields,String filter,String[] args,String sort) {
        File f=resolve(uri);
        if(fields==null)fields=new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE};
        MatrixCursor c=new MatrixCursor(fields);
        MatrixCursor.RowBuilder b=c.newRow();
        for(String s:fields){
            if (OpenableColumns.DISPLAY_NAME.equals(s)) b.add(f.getName());
            else if(OpenableColumns.SIZE.equals(s)) b.add(f.length());
            else b.add(null);
        }
        return c;
    }
    public int delete(Uri uri,String where,String[] args){throw new UnsupportedOperationException();}
    public Uri insert(Uri uri,ContentValues values){throw new UnsupportedOperationException();}
    public int update(Uri uri,ContentValues values,String where,String[] args){throw new UnsupportedOperationException();}
}
