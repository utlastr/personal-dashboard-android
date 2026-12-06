package local.personaldashboard.mobile;

import android.app.*;
import android.content.*;
import android.os.*;
import android.widget.*;

public final class GameGateActivity extends Activity {
    public void onCreate(Bundle state) {
        super.onCreate(state);
        String pkg=getIntent().getStringExtra("package");
        if(pkg==null||!GameSessions.game(this,pkg)||!AppLimits.enabled(this)) { finish(); return; }
        LinearLayout box=new LinearLayout(this); box.setOrientation(1); box.setPadding(32,48,32,24);
        TextView title=new TextView(this); title.setTextSize(24); title.setText("开始游戏前，写下本次目标"); box.addView(title);
        EditText purpose=new EditText(this); purpose.setHint("这次玩游戏要完成什么？"); box.addView(purpose);
        EditText duration=new EditText(this); duration.setSingleLine(true); duration.setHint("分钟数，例如 20、1h 20m、5:30"); box.addView(duration);
        TextView message=new TextView(this); box.addView(message);
        Button start=new Button(this); start.setText("确定并进入游戏"); box.addView(start);
        Button back=new Button(this); back.setText("返回 Dashboard / 加时"); box.addView(back);
        setContentView(box);
        long cool=GameSessions.cooldown(this);
        if(cool>0||GameSessions.remaining(this)>0) { start.setEnabled(false); message.setText("已有计时或游戏冷却中。请到 Dashboard 查看、使用唯一一次加时机会。"); }
        start.setOnClickListener(v->{
            try {
                Intent launch=getPackageManager().getLaunchIntentForPackage(pkg);
                if(launch==null) throw new IllegalArgumentException("无法启动这个游戏");
                GameSessions.begin(this,pkg,purpose.getText().toString(),duration.getText().toString());
                startActivity(launch); finish();
            } catch(Exception e) { message.setText(e.getMessage()); }
        });
        back.setOnClickListener(v->{ startActivity(new Intent(this,MainActivity.class)); finish(); });
    }
    public void onBackPressed() { startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)); finish(); }
}
