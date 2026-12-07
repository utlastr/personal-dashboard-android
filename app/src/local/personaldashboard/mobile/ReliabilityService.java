package local.personaldashboard.mobile;

import android.app.*;
import android.content.*;
import android.os.*;

public final class ReliabilityService extends Service {
    private long lastRepair;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable check=new Runnable() {
        public void run() {
            if(!AppLimits.enabled(ReliabilityService.this)) { stopSelf(); return; }
            updateNotification();
            if(!AppLimitService.connected()&&(lastRepair==0||SystemClock.elapsedRealtime()-lastRepair>=60000)) {
                lastRepair=SystemClock.elapsedRealtime();
                recoverAccessibility();
            }
            timer.postDelayed(this,10000);
        }
    };
    private void recoverAccessibility() {
        if(checkSelfPermission("android.permission.WRITE_SECURE_SETTINGS")!=android.content.pm.PackageManager.PERMISSION_GRANTED
            ||!Collector.prefs(this).getBoolean("keepAccessibility",false)) return;
        android.content.ContentResolver resolver=getContentResolver();
        String value=android.provider.Settings.Secure.getString(resolver,"enabled_accessibility_services");
        java.util.Set<String> services=new java.util.LinkedHashSet<>();
        if(value!=null&&!value.isEmpty()) java.util.Collections.addAll(services,value.split(":"));
        ComponentName ours=new ComponentName(this,AppLimitService.class);
        services.removeIf(id->ours.equals(ComponentName.unflattenFromString(id)));
        try {
            // Preserve every other service while refreshing this service's binding.
            android.provider.Settings.Secure.putString(resolver,"enabled_accessibility_services",String.join(":",services));
            services.add(ours.flattenToString());
            android.provider.Settings.Secure.putString(resolver,"enabled_accessibility_services",String.join(":",services));
            android.provider.Settings.Secure.putInt(resolver,"accessibility_enabled",1);
        } catch(SecurityException error) { android.util.Log.w("DashboardRecovery","Secure settings permission revoked",error); }
    }
    static void start(Context c) {
        if(!AppLimits.enabled(c)) return;
        try { c.startForegroundService(new Intent(c,ReliabilityService.class)); }
        catch(IllegalStateException | SecurityException error) {
            android.util.Log.w("DashboardRecovery","Could not start protection",error);
        }
    }
    public void onCreate() {
        super.onCreate();
        NotificationManager manager=getSystemService(NotificationManager.class);
        manager.createNotificationChannel(new NotificationChannel("dashboard_protection","Dashboard Protection",NotificationManager.IMPORTANCE_LOW));
        updateNotification();
        timer.post(check);
    }
    private void updateNotification() {
        PendingIntent dashboard=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class),PendingIntent.FLAG_IMMUTABLE);
        startForeground(8105,new Notification.Builder(this,"dashboard_protection")
            .setSmallIcon(android.R.drawable.ic_lock_lock).setContentTitle("Personal Dashboard")
            .setContentText(AppLimitService.connected()?"App limit protection is active.":"App limits need attention. Open Dashboard.")
            .setContentIntent(dashboard).setOngoing(true).build());
    }
    public int onStartCommand(Intent intent,int flags,int startId) { return START_STICKY; }
    public IBinder onBind(Intent intent) { return null; }
    public void onDestroy() { timer.removeCallbacksAndMessages(null); stopForeground(STOP_FOREGROUND_REMOVE); super.onDestroy(); }
}
