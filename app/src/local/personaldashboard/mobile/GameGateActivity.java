package local.personaldashboard.mobile;

import android.app.*;
import android.content.*;
import android.os.*;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.*;
import android.widget.*;

public final class GameGateActivity extends Activity {
    private String pkg;
    private EditText purpose,duration;
    private TextView message;
    private Button start;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable tick=new Runnable() { public void run() { update(); timer.postDelayed(this,1000); } };
    private int dp(int value) { return Math.round(value*getResources().getDisplayMetrics().density); }
    private TextView text(String value,int size,int color) {
        TextView view=new TextView(this); view.setText(value); view.setTextSize(size); view.setTextColor(color); return view;
    }
    private void space(LinearLayout box,int value) { View gap=new View(this); box.addView(gap,new LinearLayout.LayoutParams(1,dp(value))); }
    public void onCreate(Bundle state) { super.onCreate(state); render(state); }
    public void onNewIntent(Intent intent) { super.onNewIntent(intent); setIntent(intent); render(null); }
    private void render(Bundle saved) {
        pkg=getIntent().getStringExtra("package");
        if(pkg==null||!GameSessions.game(this,pkg)||!AppLimits.enabled(this)) { finish(); return; }
        int ink=Color.rgb(28,40,55),blue=Color.rgb(54,91,153),muted=Color.rgb(92,107,126);
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR|View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        android.widget.FrameLayout safe=new android.widget.FrameLayout(this); safe.setBackgroundColor(Color.rgb(244,247,251));
        ScrollView scroll=new ScrollView(this); scroll.setFillViewport(true); safe.addView(scroll);
        LinearLayout box=new LinearLayout(this); box.setOrientation(1); box.setPadding(dp(24),dp(28),dp(24),dp(24)); scroll.addView(box);
        String name=pkg;
        try { name=getPackageManager().getApplicationLabel(getPackageManager().getApplicationInfo(pkg,0)).toString(); } catch(Exception ignored) {}
        TextView app=text(name,15,blue); app.setTypeface(null,Typeface.BOLD); box.addView(app); space(box,12);
        TextView title=text("有目标地玩一会儿",30,ink); title.setTypeface(null,Typeface.BOLD); box.addView(title); space(box,8);
        box.addView(text("写下这次要做的事，再决定给自己多久。",15,muted)); space(box,28);
        LinearLayout card=new LinearLayout(this); card.setOrientation(1); card.setPadding(dp(20),dp(20),dp(20),dp(20));
        GradientDrawable background=new GradientDrawable(); background.setColor(Color.WHITE); background.setCornerRadius(dp(20)); card.setBackground(background); box.addView(card);
        card.addView(text("本次目标",14,ink)); space(card,8);
        purpose=new EditText(this); purpose.setId(1001); purpose.setTextSize(17); purpose.setTextColor(ink); purpose.setHint("例如：完成每日任务，或打完一局"); purpose.setMinLines(2); purpose.setMaxLines(5); purpose.setGravity(Gravity.TOP); card.addView(purpose); space(card,20);
        card.addView(text("计划时长",14,ink));
        duration=new EditText(this); duration.setId(1002); duration.setSingleLine(true); duration.setTextSize(24); duration.setTextColor(ink); duration.setHint("20"); card.addView(duration);
        card.addView(text("纯数字为分钟 · 也支持 1h 20m、5:30",12,muted)); space(card,12);
        LinearLayout presets=new LinearLayout(this);
        for(String minutes:new String[]{"10","20","30"}) {
            Button button=new Button(this); button.setText(minutes+" 分钟"); button.setMinHeight(dp(48));
            presets.addView(button,new LinearLayout.LayoutParams(0,-2,1)); button.setOnClickListener(v->duration.setText(minutes));
        }
        card.addView(presets); space(box,20);
        message=text("",14,muted); message.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE); box.addView(message); space(box,16);
        start=new Button(this); start.setText("确定并进入游戏"); start.setTextColor(Color.WHITE); start.setBackgroundTintList(android.content.res.ColorStateList.valueOf(blue)); start.setMinHeight(dp(56)); box.addView(start);
        Button back=new Button(this); back.setText("返回 Dashboard"); back.setMinHeight(dp(48)); box.addView(back); space(box,12);
        box.addView(text("这个游戏有独立的计时和 10 分钟冷却。\n每次仅可在 Dashboard 加时一次。",13,muted));
        setContentView(safe); SafeArea.apply(this,safe);
        if(saved!=null) { purpose.setText(saved.getString("purpose","")); duration.setText(saved.getString("duration","")); }
        start.setOnClickListener(v->{
            try {
                Intent launch=getPackageManager().getLaunchIntentForPackage(pkg);
                if(launch==null) throw new IllegalArgumentException("无法启动这个游戏");
                if(!GameSessions.allowed(this,pkg)) GameSessions.begin(this,pkg,purpose.getText().toString(),duration.getText().toString());
                startActivity(launch); finish();
            } catch(Exception e) { message.setText(e.getMessage()); }
        });
        back.setOnClickListener(v->{ startActivity(new Intent(this,MainActivity.class)); finish(); }); update();
    }
    private void update() {
        if(pkg==null||message==null) return;
        long left=GameSessions.remaining(this,pkg),cool=GameSessions.cooldown(this,pkg);
        start.setEnabled(left>0||cool<=0);
        start.setText(left>0?"继续本次游戏":"确定并进入游戏");
        if(left>0) message.setText("本次剩余 "+((left+59999)/60000)+" 分钟，可直接继续。");
        else if(cool>0) message.setText("这个游戏冷却中，还需 "+((cool+59999)/60000)+" 分钟。可回 Dashboard 查看加时机会。");
        else message.setText("准备好后，确认开始计时。");
    }
    protected void onSaveInstanceState(Bundle state) { if(purpose!=null) { state.putString("purpose",purpose.getText().toString()); state.putString("duration",duration.getText().toString()); } super.onSaveInstanceState(state); }
    public void onResume() { super.onResume(); timer.post(tick); }
    public void onPause() { timer.removeCallbacks(tick); super.onPause(); }
    public void onBackPressed() { startActivity(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)); finish(); }
}
