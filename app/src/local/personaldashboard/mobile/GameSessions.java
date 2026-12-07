package local.personaldashboard.mobile;

import android.content.*;
import android.content.pm.*;
import android.os.SystemClock;
import java.util.*;
import org.json.*;

final class GameSessions {
    static final long COOLDOWN=600000;
    static boolean game(Context c,String pkg) {
        if(Collector.prefs(c).getStringSet("gamePackages",Collections.emptySet()).contains(pkg)) return true;
        try {
            ApplicationInfo app=c.getPackageManager().getApplicationInfo(pkg,0);
            return app.category==ApplicationInfo.CATEGORY_GAME || (app.flags&ApplicationInfo.FLAG_IS_GAME)!=0;
        } catch(PackageManager.NameNotFoundException e) { return false; }
    }
    static synchronized SharedPreferences session(Context c,String pkg) {
        SharedPreferences p=c.getSharedPreferences("game-session-"+pkg,Context.MODE_PRIVATE);
        SharedPreferences old=Collector.prefs(c);
        if(!p.contains("initialized")) {
            SharedPreferences.Editor edit=p.edit().putBoolean("initialized",true);
            if(pkg.equals(old.getString("gamePackage",""))) {
                edit.putString("gamePackage",pkg).putString("gamePurpose",old.getString("gamePurpose",""))
                    .putLong("gameEnd",old.getLong("gameEnd",0)).putLong("gameCooldown",old.getLong("gameCooldown",0))
                    .putInt("gameBootCount",old.getInt("gameBootCount",0)).putBoolean("gameExtended",old.getBoolean("gameExtended",false));
            }
            edit.commit();
        }
        return p;
    }
    private static void track(Context c,String pkg) {
        Set<String> packages=new HashSet<>(Collector.prefs(c).getStringSet("gameSessionPackages",Collections.emptySet()));
        packages.add(pkg);
        if(!Collector.prefs(c).edit().putStringSet("gameSessionPackages",packages).commit()) throw new IllegalStateException("计时保存失败");
    }
    static JSONArray states(Context c) throws JSONException {
        Set<String> packages=new TreeSet<>(Collector.prefs(c).getStringSet("gameSessionPackages",Collections.emptySet()));
        String legacy=Collector.prefs(c).getString("gamePackage","");
        if(!legacy.isEmpty()) packages.add(legacy);
        JSONArray result=new JSONArray();
        for(String pkg:packages) {
            JSONObject row=state(c,pkg);
            if(row.getLong("remaining")>0||row.getLong("cooldown")>0) result.put(row);
        }
        return result;
    }
    static long now() { return SystemClock.elapsedRealtime(); }
    static synchronized long remaining(Context c,String pkg) {
        SharedPreferences p=session(c,pkg);
        long elapsed=now();
        int boot=android.provider.Settings.Global.getInt(c.getContentResolver(),"boot_count",0);
        if(p.contains("gameBootCount")&&p.getInt("gameBootCount",boot)!=boot) {
            p.edit().putLong("gameEnd",0).putLong("gameCooldown",elapsed+COOLDOWN).putLong("gameBoot",elapsed).commit();
            p.edit().putInt("gameBootCount",boot).putBoolean("gameExtended",true).commit();
        }
        return p.getLong("gameEnd",0)-elapsed;
    }
    static synchronized long cooldown(Context c,String pkg) {
        remaining(c,pkg);
        return Math.max(0,session(c,pkg).getLong("gameCooldown",0)-now());
    }
    static synchronized boolean allowed(Context c,String pkg) {
        return remaining(c,pkg)>0;
    }
    static synchronized void begin(Context c,String pkg,String purpose,String duration) {
        if(!game(c,pkg)) throw new IllegalArgumentException("应用未归类为游戏");
        if(purpose.trim().isEmpty()) throw new IllegalArgumentException("请填写本次游戏目标");
        if(remaining(c,pkg)>0||cooldown(c,pkg)>0) throw new IllegalArgumentException("已有计时或仍在冷却中");
        long end=now()+GameTime.parse(duration);
        track(c,pkg);
        if(!session(c,pkg).edit().putInt("gameBootCount",android.provider.Settings.Global.getInt(c.getContentResolver(),"boot_count",0)).putString("gamePackage",pkg).putString("gamePurpose",purpose.trim())
            .putLong("gameEnd",end).putLong("gameBoot",now()).putLong("gameCooldown",end+COOLDOWN)
            .putBoolean("gameExtended",false).commit()) throw new IllegalStateException("计时保存失败");
    }
    static synchronized void extend(Context c,String pkg,String duration) {
        remaining(c,pkg);
        SharedPreferences p=session(c,pkg);
        if(p.getString("gamePackage","").isEmpty()||p.getBoolean("gameExtended",false)) throw new IllegalArgumentException("本次加时机会已用完");
        if(remaining(c,pkg)<=0&&cooldown(c,pkg)<=0) throw new IllegalArgumentException("本次游戏已结束");
        long end=Math.max(now(),p.getLong("gameEnd",0))+GameTime.parse(duration);
        if(!p.edit().putLong("gameEnd",end).putLong("gameCooldown",end+COOLDOWN).putBoolean("gameExtended",true).commit())
            throw new IllegalStateException("加时保存失败");
    }
    static JSONObject state(Context c,String pkg) throws JSONException {
        SharedPreferences p=session(c,pkg);
        long left=Math.max(0,remaining(c,pkg)),cool=cooldown(c,pkg);
        String name=pkg;
        try { name=c.getPackageManager().getApplicationLabel(c.getPackageManager().getApplicationInfo(pkg,0)).toString(); }
        catch(PackageManager.NameNotFoundException ignored) {}
        return new JSONObject().put("name",name).put("package",pkg).put("purpose",p.getString("gamePurpose",""))
            .put("remaining",left).put("cooldown",left>0?0:cool).put("canExtend",(left>0||cool>0)&&!p.getBoolean("gameExtended",false));
    }
    static JSONArray apps(Context c) throws JSONException {
        JSONArray result=new JSONArray();
        for(ResolveInfo row:c.getPackageManager().queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),0)) {
            String pkg=row.activityInfo.packageName;
            if(pkg.equals(c.getPackageName())) continue;
            result.put(new JSONObject().put("package",pkg).put("name",row.loadLabel(c.getPackageManager()).toString()).put("game",game(c,pkg)));
        }
        return result;
    }
}
