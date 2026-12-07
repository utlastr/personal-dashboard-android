package local.personaldashboard.mobile;

import android.app.*;
import android.content.*;
import android.os.*;
import java.io.*;
import java.util.*;

public final class GameTests extends Instrumentation {
    private void check(boolean value,String message) { if(!value) throw new AssertionError(message); }
    private void rejected(Runnable action,String label) {
        try { action.run(); } catch(IllegalArgumentException expected) { return; }
        throw new AssertionError(label);
    }
    private String shell(String command) throws Exception {
        try(InputStream in=new ParcelFileDescriptor.AutoCloseInputStream(getUiAutomation(UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES).executeShellCommand(command));
            ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] bytes=new byte[4096]; int n; while((n=in.read(bytes))!=-1) out.write(bytes,0,n); return out.toString("UTF-8");
        }
    }
    public void onCreate(Bundle args) { super.onCreate(args); start(); }
    public void onStart() {
        Bundle result=new Bundle();
        try {
            check(GameTime.parse("20")==1200000,"bare minutes");
            check(GameTime.parse("1h 20m")==4800000,"combined units");
            check(GameTime.parse("1小时30分钟")==5400000,"Chinese units");
            check(GameTime.parse("5:30")==330000,"short form");
            check(GameTime.parse("1:02:03")==3723000,"long form");
            check(GameTime.parse("0.5")==30000,"decimal");
            for(String bad:new String[]{"", "-1", "0", "hello20", "1h garbage", "5:99", "99999999"})
                rejected(()->GameTime.parse(bad),"invalid duration "+bad);
            Context c=getTargetContext(); SharedPreferences p=Collector.prefs(c);
            String pkg="fixture.game";
            Collector.prefs(c).edit().remove("gamePackage").commit();
            GameSessions.session(c,pkg).edit().clear().commit();
            GameSessions.session(c,"fixture.other").edit().clear().commit();
            p.edit().remove("gameEnd").remove("gameCooldown").remove("gameBootCount").putStringSet("gamePackages",new HashSet<>(Arrays.asList(pkg,"fixture.other"))).putBoolean("limitsEnabled",true).commit();
            p=GameSessions.session(c,pkg);
            check(GameSessions.game(c,pkg),"manual category");
            rejected(()->GameSessions.begin(c,pkg,"", "1"),"purpose required");
            GameSessions.begin(c,pkg,"Finish one level","2秒");
            check(GameSessions.allowed(c,pkg),"start grants target");
            check(!GameSessions.allowed(c,"fixture.other"),"unstarted game denied");
            GameSessions.begin(c,"fixture.other","Independent session","5分钟");
            long otherEnd=GameSessions.session(c,"fixture.other").getLong("gameEnd",0);
            check(GameSessions.allowed(c,"fixture.other")&&GameSessions.allowed(c,pkg),"both independent timers active");
            check(GameSessions.states(c).length()>=2,"dashboard lists both games");
            rejected(()->GameSessions.begin(c,pkg,"again","10"),"cannot reset active timer");
            GameSessions.extend(c,pkg,"1秒");
            rejected(()->GameSessions.extend(c,pkg,"1"),"second extension denied");
            check(GameSessions.session(c,"fixture.other").getLong("gameEnd",0)==otherEnd,"extension does not affect another game");
            check(GameSessions.state(c,"fixture.other").getBoolean("canExtend"),"other game retains own extension");
            Context restored=c.createPackageContext(c.getPackageName(),0);
            check(GameSessions.allowed(restored,pkg),"new context restores saved timer");
            Thread.sleep(3100);
            check(!GameSessions.allowed(c,pkg),"deadline expires");
            check(GameSessions.cooldown(c,pkg)>590000,"ten minute cooldown");
            check(GameSessions.allowed(c,"fixture.other"),"one game cooldown does not stop another game");
            rejected(()->GameSessions.begin(c,pkg,"again","1"),"cooldown denies new game");
            p.edit().putLong("gameCooldown",0).commit();
            GameSessions.begin(c,pkg,"new session","1秒");
            check(GameSessions.state(c,pkg).getBoolean("canExtend"),"new session one extension");
            p.edit().putInt("gameBootCount",-100).commit();
            rejected(()->GameSessions.extend(c,pkg,"1"),"reboot cannot grant an extension before state refresh");
            check(!GameSessions.allowed(c,pkg)&&GameSessions.cooldown(c,pkg)>590000,"reboot invalidates timer with cooldown");
            check(!GameSessions.state(c,pkg).getBoolean("canExtend"),"reboot cannot restore extension");
            shell("settings put secure enabled_accessibility_services local.personaldashboard.mobile/local.personaldashboard.mobile.AppLimitService");
            shell("settings put secure accessibility_enabled 1");
            long deadline=SystemClock.uptimeMillis()+8000;
            while(!AppLimitService.connected()&&SystemClock.uptimeMillis()<deadline) Thread.sleep(100);
            check(AppLimitService.connected(),"accessibility connected");
            shell("am start -W -n fixture.game/fixture.LimitActivity"); Thread.sleep(1200);
            check(shell("dumpsys activity activities").contains("GameGateActivity"),"launch intercepted by game gate");
            p.edit().putLong("gameCooldown",0).commit();
            GameSessions.begin(c,pkg,"expiry enforcement","2秒");
            shell("am start -W -n fixture.game/fixture.LimitActivity");
            Thread.sleep(3500);
            String dump=shell("dumpsys activity activities");
            for(String line:dump.split("\n")) if(line.contains("mResumedActivity:")) check(!line.contains("fixture.game"),"expired game leaves foreground");
            check(SearchOnlyGuard.homeLabel("推荐")&&!SearchOnlyGuard.homeLabel("搜索"),"feed labels");
            result.putString("result","PASS: independent per-game timers, per-game extensions and cooldowns, context persistence, duration parsing, reboot, launch gate and timeout exit");
            finish(Activity.RESULT_OK,result);
        } catch(Throwable e) { result.putString("error",e.toString()); finish(Activity.RESULT_CANCELED,result); }
    }
}
