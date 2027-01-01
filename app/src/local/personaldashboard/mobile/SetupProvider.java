package local.personaldashboard.mobile;

import android.content.*;
import android.database.*;
import android.net.Uri;
import android.os.*;
import org.json.*;

/** Only the trusted USB shell and Dashboard's own process can use this bridge. */
public final class SetupProvider extends ContentProvider {
    private void authorize() {
        int uid=Binder.getCallingUid();
        if(uid!=2000&&uid!=android.os.Process.myUid()) throw new SecurityException("USB shell access required");
    }
    public boolean onCreate() { return true; }
    public Cursor query(Uri uri,String[] projection,String selection,String[] args,String sort) {
        authorize();
        if(!"/state".equals(uri.getPath())) throw new IllegalArgumentException("Unknown setup path");
        try {
            MatrixCursor result=new MatrixCursor(new String[]{"payload"});
            result.addRow(new Object[]{SetupChecks.state(getContext()).toString()}); return result;
        } catch(JSONException e) { throw new IllegalStateException(e); }
    }
    public Bundle call(String method,String arg,Bundle extras) {
        authorize();
        if(!"acknowledge".equals(method)||extras==null) throw new IllegalArgumentException("Unknown setup operation");
        try {
            String encoded=extras.getString("report","");
            if(encoded.length()>16000) throw new IllegalArgumentException("Setup response too large");
            String json=new String(android.util.Base64.decode(encoded,android.util.Base64.DEFAULT),java.nio.charset.StandardCharsets.UTF_8);
            SetupChecks.acknowledge(getContext(),Long.parseLong(arg),new JSONObject(json));
            Bundle result=new Bundle(); result.putBoolean("accepted",true); return result;
        } catch(JSONException e) { throw new IllegalArgumentException(e); }
    }
    public String getType(Uri uri) { authorize(); return "application/json"; }
    public Uri insert(Uri uri,ContentValues values) { throw new UnsupportedOperationException(); }
    public int update(Uri uri,ContentValues values,String where,String[] args) { throw new UnsupportedOperationException(); }
    public int delete(Uri uri,String where,String[] args) { throw new UnsupportedOperationException(); }
}
