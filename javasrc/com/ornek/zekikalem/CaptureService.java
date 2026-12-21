package com.ornek.zekikalem;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;

/**
 * Android 10+ MediaProjection icin "mediaProjection" turunde on plan servisi
 * sarttir. Bu servis bildirimi gosterir ve ekran yakalamayi kurar.
 */
public class CaptureService extends Service {
    private static final String CH = "zk_capture";
    private static final int NID = 4711;

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    @Override
    public int onStartCommand(Intent in, int flags, int startId) {
        try {
            NotificationManager nm =
                    (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            Notification.Builder b;
            if (Build.VERSION.SDK_INT >= 26) {
                NotificationChannel ch = new NotificationChannel(
                        CH, "Zeki Kalem", NotificationManager.IMPORTANCE_LOW);
                nm.createNotificationChannel(ch);
                b = new Notification.Builder(this, CH);
            } else {
                b = new Notification.Builder(this);
            }
            b.setContentTitle("Zeki Kalem");
            b.setContentText("Ekran g\u00f6r\u00fcnt\u00fcs\u00fc i\u00e7in ekran payla\u015f\u0131m\u0131 a\u00e7\u0131k");
            b.setSmallIcon(getApplicationInfo().icon);
            b.setOngoing(true);
            Notification n = b.build();

            if (Build.VERSION.SDK_INT >= 29) {
                startForeground(NID, n,
                        ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION);
            } else {
                startForeground(NID, n);
            }

            int code = in.getIntExtra("code", 0);
            Intent data = (Intent) in.getParcelableExtra("data");
            ScreenGrab.begin(this, code, data);
        } catch (Throwable t) {
            ScreenGrab.err = "servis: " + t;
            stopSelf();
        }
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        ScreenGrab.release();
        super.onDestroy();
    }
}
