package local.personaldashboard.mobile;

import android.app.*;
import android.content.*;
import android.os.*;
import android.provider.Settings;
import java.io.*;

public final class PermissionSettingsTests extends Instrumentation {
    private volatile MainActivity launched;
    public Activity newActivity(ClassLoader loader,String name,Intent intent) throws InstantiationException,IllegalAccessException,ClassNotFoundException {
        Activity activity=super.newActivity(loader,name,intent);
        if(activity instanceof MainActivity) launched=(MainActivity)activity;
        return activity;
    }
    public void onCreate(Bundle args) { super.onCreate(args); start(); }
    private String shell(String command) throws Exception {
        try(InputStream input=new ParcelFileDescriptor.AutoCloseInputStream(getUiAutomation().executeShellCommand(command));
            ByteArrayOutputStream output=new ByteArrayOutputStream()) {
            byte[] data=new byte[4096]; int count;
            while((count=input.read(data))!=-1) output.write(data,0,count);
            return output.toString("UTF-8");
        }
    }
    public void onStart() {
        Bundle result=new Bundle();
        try {
            shell("am start -W -f 268468224 -n local.personaldashboard.mobile/.MainActivity");
            MainActivity activity=launched;
            if(activity==null) throw new AssertionError("Dashboard activity did not launch");
            runOnMainSync(()->{
                android.view.View root=((android.view.ViewGroup)activity.findViewById(android.R.id.content)).getChildAt(0);
                android.view.WindowInsets insets=root.getRootWindowInsets();
                if(insets==null) throw new AssertionError("No window insets");
                if(android.os.Build.VERSION.SDK_INT>=30) {
                    android.graphics.Insets bars=insets.getInsets(android.view.WindowInsets.Type.systemBars()|android.view.WindowInsets.Type.displayCutout());
                    if(root.getPaddingTop()<bars.top||root.getPaddingBottom()<bars.bottom) throw new AssertionError("System bars overlap content");
                }
            });
            for(String action:new String[]{Settings.ACTION_ACCESSIBILITY_SETTINGS,Settings.ACTION_USAGE_ACCESS_SETTINGS,"local.personaldashboard.INVALID_SETTINGS"}) {
                shell("am start -W -n local.personaldashboard.mobile/.MainActivity");
                runOnMainSync(()->activity.openPermissionSettings(action));
                Thread.sleep(800);
                String resumed="";
                for(String line:shell("dumpsys activity activities").split("\n"))
                    if(line.contains("mResumedActivity:")) resumed=line;
                if(!resumed.contains("com.android.settings")) throw new AssertionError("Settings did not open: "+action+" "+resumed);
                if(action.equals(Settings.ACTION_ACCESSIBILITY_SETTINGS)&&!resumed.contains("AccessibilitySettings")) throw new AssertionError("Wrong accessibility destination: "+resumed);
                if(action.equals(Settings.ACTION_USAGE_ACCESS_SETTINGS)&&!resumed.contains("UsageAccessSettings")) throw new AssertionError("Wrong usage destination: "+resumed);
            }
            runOnMainSync(activity::openAppSettings);
            Thread.sleep(800);
            String details=shell("dumpsys activity activities");
            if(!details.contains("dat=package:local.personaldashboard.mobile")||!details.contains("InstalledAppDetails"))
                throw new AssertionError("Dashboard app settings did not open");
            runOnMainSync(activity::finish);
            result.putString("result","PASS: safe area system bar insets, accessibility overview, usage access overview, unsupported-action fallback, Dashboard app settings");
            finish(Activity.RESULT_OK,result);
        } catch(Throwable error) { result.putString("error",error.toString()); finish(Activity.RESULT_CANCELED,result); }
    }
}
