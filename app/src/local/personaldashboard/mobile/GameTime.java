package local.personaldashboard.mobile;

import java.util.Locale;
import java.util.regex.*;

final class GameTime {
    static long parse(String input) {
        String value=input.trim().toLowerCase(Locale.ROOT).replace('：',':');
        double seconds=0;
        if(value.matches("[0-9]+(?:\\.[0-9]+)?")) seconds=Double.parseDouble(value)*60;
        else if(value.matches("[0-9]+:[0-5][0-9](?::[0-5][0-9])?")) {
            String[] parts=value.split(":");
            for(String part:parts) seconds=seconds*60+Integer.parseInt(part);
        } else {
            Matcher m=Pattern.compile("([0-9]+(?:\\.[0-9]+)?)\\s*(hours?|hrs?|h|小时|时|minutes?|mins?|m|分钟|分|seconds?|secs?|s|秒钟|秒)").matcher(value);
            int end=0;
            while(m.find()) {
                if(!value.substring(end,m.start()).trim().isEmpty()) throw new IllegalArgumentException("无法识别时长");
                String unit=m.group(2);
                seconds+=Double.parseDouble(m.group(1))*(unit.startsWith("h")||unit.equals("小时")||unit.equals("时")?3600:
                    unit.startsWith("m")||unit.startsWith("分")?60:1);
                end=m.end();
            }
            if(end==0||!value.substring(end).trim().isEmpty()) throw new IllegalArgumentException("请输入分钟数，或 1h 20m / 5:30 / 30秒");
        }
        if(!Double.isFinite(seconds)||seconds<1||seconds>86400) throw new IllegalArgumentException("时长须在 1 秒至 24 小时之间");
        return Math.round(seconds*1000);
    }
}
