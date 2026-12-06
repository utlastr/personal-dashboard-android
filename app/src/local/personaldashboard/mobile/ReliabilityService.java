package local.personaldashboard.mobile;

import android.app.*;
import android.content.*;
import android.os.*;

public final class ReliabilityService extends Service {
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable check=new Runnable() {
        public void run() {
            if(!AppLimits.enabled(ReliabilityService.this)) { stopSelf(); return; }
            updateNotification();
            timer.postDelayed(this,10000);
        }
    };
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
