package local.personaldashboard.mobile;

import android.accessibilityservice.AccessibilityService;
import android.graphics.Color;
import android.view.*;
import android.view.accessibility.*;
import android.widget.*;

final class SearchOnlyGuard {
    private final AccessibilityService service;
    private View cover;
    private String current="";
    private boolean searching;
    private boolean awaitingSearch;
    private long requested;
    SearchOnlyGuard(AccessibilityService s) { service=s; }
    static boolean homeLabel(String text) {
        return text.equals("推荐")||text.equals("首页")||text.equals("精选")||text.equals("关注")||text.equals("朋友")||text.equals("同城")||text.equals("商城")||text.equals("直播");
    }
    private boolean home(AccessibilityNodeInfo node,int depth) {
        if(node==null||depth>30) return false;
        String text=node.getText()==null?"":node.getText().toString();
        String desc=node.getContentDescription()==null?"":node.getContentDescription().toString();
        if(node.isSelected()&&(homeLabel(text)||homeLabel(desc))) return true;
        for(int i=0;i<node.getChildCount();i++) {
            AccessibilityNodeInfo child=node.getChild(i);
            if(child==null) continue;
            try { if(home(child,depth+1)) return true; } finally { child.recycle(); }
        }
        return false;
    }
    private AccessibilityNodeInfo search(AccessibilityNodeInfo node,int depth) {
        if(node==null||depth>30) return null;
        String text=node.getText()==null?"":node.getText().toString();
        String desc=node.getContentDescription()==null?"":node.getContentDescription().toString();
        String id=node.getViewIdResourceName()==null?"":node.getViewIdResourceName().toLowerCase(java.util.Locale.ROOT);
        if((text.equals("搜索")||desc.startsWith("搜索")||desc.equalsIgnoreCase("search")||id.endsWith("/search")||id.endsWith("/search_icon"))&&node.isVisibleToUser())
            return AccessibilityNodeInfo.obtain(node);
        for(int i=0;i<node.getChildCount();i++) {
            AccessibilityNodeInfo child=node.getChild(i);
            if(child==null) continue;
            try { AccessibilityNodeInfo found=search(child,depth+1); if(found!=null) return found; } finally { child.recycle(); }
        }
        return null;
    }
    void update(String pkg,AccessibilityNodeInfo root) {
        if(!AppLimits.restricted(pkg)||!AppLimits.enabled(service)) { reset(); return; }
        if(!pkg.equals(current)) { current=pkg; searching=false; awaitingSearch=false; }
        boolean homepage=home(root,0);
        if(awaitingSearch) {
            if(homepage&&android.os.SystemClock.elapsedRealtime()-requested<1500) { show(); return; }
            awaitingSearch=false;
            searching=!homepage;
        }
        if(homepage) searching=false;
        if(!searching) show(); else hide();
    }
    private void show() {
        if(cover!=null) return;
        LinearLayout panel=new LinearLayout(service); panel.setOrientation(1); panel.setGravity(Gravity.CENTER);
        panel.setBackgroundColor(Color.WHITE); panel.setPadding(40,40,40,40);
        Button button=new Button(service); button.setText("搜索"); panel.addView(button);
        button.setOnClickListener(v->{
            AccessibilityNodeInfo root=service.getRootInActiveWindow();
            if(root==null) return;
            AccessibilityNodeInfo target=null;
            try { target=search(root,0); }
            finally { root.recycle(); }
            boolean opened=false;
            while(target!=null) {
                if(target.isClickable()) { opened=target.performAction(AccessibilityNodeInfo.ACTION_CLICK); target.recycle(); break; }
                AccessibilityNodeInfo parent=target.getParent(); target.recycle(); target=parent;
            }
            if(opened) { awaitingSearch=true; requested=android.os.SystemClock.elapsedRealtime(); }
            else Toast.makeText(service,"未找到此版本的搜索入口，推荐页继续屏蔽",Toast.LENGTH_SHORT).show();
        });
        WindowManager.LayoutParams params=new WindowManager.LayoutParams(-1,-1,WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE|WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,android.graphics.PixelFormat.OPAQUE);
        try { service.getSystemService(WindowManager.class).addView(panel,params); cover=panel; }
        catch(RuntimeException e) { service.performGlobalAction(AccessibilityService.GLOBAL_ACTION_HOME); }
    }
    void hide() {
        if(cover!=null) { try { service.getSystemService(WindowManager.class).removeView(cover); } catch(RuntimeException ignored) {} cover=null; }
    }
    void reset() { hide(); current=""; searching=false; awaitingSearch=false; }
}
