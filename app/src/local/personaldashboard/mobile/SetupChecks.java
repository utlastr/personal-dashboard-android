package local.personaldashboard.mobile;

import android.content.*;
import android.net.*;
import android.provider.Settings;
import org.json.*;

final class SetupChecks {
    static synchronized void run(Context c,boolean manual) {
        SharedPreferences p=Collector.prefs(c);
        boolean pending=p.getLong("setupRequested",0)>p.getLong("setupAcknowledged",0);
        long id=pending?p.getLong("setupRequested",0):Math.max(System.currentTimeMillis(),p.getLong("setupRequested",0)+1);
        p.edit().putLong("setupChecked",System.currentTimeMillis())
            .putLong("setupRequested",id).putBoolean("setupManual",manual||(pending&&p.getBoolean("setupManual",false))).commit();
        // Reuse only the recovery authorization the user already enabled.
        if(p.getBoolean("keepAccessibility",false)) ReliabilityService.start(c);
    }
    static JSONObject state(Context c) throws JSONException {
        SharedPreferences p=Collector.prefs(c);
        ConnectivityManager manager=c.getSystemService(ConnectivityManager.class);
        Network network=manager==null?null:manager.getActiveNetwork();
        NetworkCapabilities caps=network==null?null:manager.getNetworkCapabilities(network);
        return new JSONObject().put("checked",p.getLong("setupChecked",0))
            .put("requested",p.getLong("setupRequested",0)).put("manual",p.getBoolean("setupManual",false))
            .put("acknowledged",p.getLong("setupAcknowledged",0))
            .put("usbDebugging",Settings.Global.getInt(c.getContentResolver(),Settings.Global.ADB_ENABLED,0)==1)
            .put("usage",Collector.allowed(c)).put("permissions",AppLimits.state(c))
            .put("clashInstalled",AppLimits.installed(c,"com.github.metacubex.clash.meta"))
            .put("vpnActive",caps!=null&&caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN))
            .put("desktop",new JSONObject(p.getString("setupDesktop","{}")));
    }
    static synchronized void acknowledge(Context c,long request,JSONObject report) throws JSONException {
        SharedPreferences p=Collector.prefs(c);
        if(request!=p.getLong("setupRequested",0)) throw new IllegalArgumentException("Stale setup response");
        if(report.toString().length()>8192) throw new IllegalArgumentException("Setup response too large");
        SharedPreferences.Editor editor=p.edit().putString("setupDesktop",report.toString());
        if(!report.optBoolean("deferred")) editor.putLong("setupAcknowledged",request);
        editor.commit();
        if(p.getBoolean("keepAccessibility",false)) ReliabilityService.start(c);
    }
}
