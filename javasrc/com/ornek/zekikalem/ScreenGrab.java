package com.ornek.zekikalem;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.media.Image;
import android.media.ImageReader;
import android.media.projection.MediaProjection;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.DisplayMetrics;
import android.view.WindowManager;

import java.nio.ByteBuffer;

/**
 * Zeki Kalem "Her yerde" modu icin ekran yakalama yardimcisi.
 * Python (pyjnius) tarafindan cagrilir. Izin verildikten sonra ekrani
 * surekli "aynalar", en son kareyi hafizada tutar; grab() o kareyi verir.
 */
public class ScreenGrab {
    public static final int REQ = 7311;

    private static final Object LOCK = new Object();
    private static MediaProjection proj;
    private static VirtualDisplay vd;
    private static ImageReader reader;
    private static HandlerThread ht;
    private static Image last;
    public static volatile String err = "";

    /** Sistemin "ekrani kaydet/yayinla" izin penceresini acar. */
    public static void ask(Activity a) {
        MediaProjectionManager m = (MediaProjectionManager)
                a.getSystemService(Context.MEDIA_PROJECTION_SERVICE);
        a.startActivityForResult(m.createScreenCaptureIntent(), REQ);
    }

    /** Izin sonucunu alinca: on plan servisini baslatir (yakalama orada kurulur). */
    public static void startService(Context c, int code, Intent data) {
        err = "";
        Intent i = new Intent(c, CaptureService.class);
        i.putExtra("code", code);
        i.putExtra("data", data);
        if (Build.VERSION.SDK_INT >= 26) {
            c.startForegroundService(i);
        } else {
            c.startService(i);
        }
    }

    public static void stopService(Context c) {
        try {
            c.stopService(new Intent(c, CaptureService.class));
        } catch (Throwable t) {
            // onemsiz
        }
        release();
    }

    public static boolean isActive() {
        synchronized (LOCK) {
            return vd != null && reader != null;
        }
    }

    public static String lastError() {
        return err;
    }

    /** CaptureService icinden, startForeground'dan SONRA cagrilir. */
    static void begin(Context c, int code, Intent data) throws Exception {
        release();
        MediaProjectionManager m = (MediaProjectionManager)
                c.getSystemService(Context.MEDIA_PROJECTION_SERVICE);
        MediaProjection p = m.getMediaProjection(code, data);
        if (p == null) {
            throw new IllegalStateException("MediaProjection alinamadi");
        }
        DisplayMetrics dm = new DisplayMetrics();
        WindowManager wm = (WindowManager) c.getSystemService(Context.WINDOW_SERVICE);
        wm.getDefaultDisplay().getRealMetrics(dm);
        int w = dm.widthPixels;
        int h = dm.heightPixels;

        HandlerThread t = new HandlerThread("zk-grab");
        t.start();
        Handler hd = new Handler(t.getLooper());

        // Android 14: callback, createVirtualDisplay'den ONCE kaydedilmeli.
        p.registerCallback(new MediaProjection.Callback() {
            @Override
            public void onStop() {
                release();
            }
        }, hd);

        ImageReader r = ImageReader.newInstance(w, h, PixelFormat.RGBA_8888, 3);
        r.setOnImageAvailableListener(new ImageReader.OnImageAvailableListener() {
            @Override
            public void onImageAvailable(ImageReader rd) {
                onFrame(rd);
            }
        }, hd);

        VirtualDisplay v = p.createVirtualDisplay("zekikalem", w, h, dm.densityDpi,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
                r.getSurface(), null, hd);

        synchronized (LOCK) {
            proj = p;
            ht = t;
            reader = r;
            vd = v;
        }
    }

    private static void onFrame(ImageReader r) {
        Image im;
        try {
            im = r.acquireLatestImage();
        } catch (Throwable t) {
            return;
        }
        if (im == null) {
            return;
        }
        synchronized (LOCK) {
            if (last != null) {
                try {
                    last.close();
                } catch (Throwable t) {
                    // onemsiz
                }
            }
            last = im;
        }
    }

    /** En son ekran karesini Bitmap olarak verir (yoksa null). */
    public static Bitmap grab() {
        synchronized (LOCK) {
            if (last == null) {
                return null;
            }
            try {
                Image.Plane pl = last.getPlanes()[0];
                ByteBuffer src = pl.getBuffer();
                int ps = pl.getPixelStride();
                int rs = pl.getRowStride();
                int w = last.getWidth();
                int h = last.getHeight();
                int pad = (rs - ps * w) / ps;

                // Son satirda dolgu olmayabilir: tam boyutlu tampona kopyala.
                ByteBuffer full = ByteBuffer.allocateDirect(rs * h);
                src.rewind();
                full.put(src);
                full.rewind();

                Bitmap b = Bitmap.createBitmap(w + pad, h, Bitmap.Config.ARGB_8888);
                b.copyPixelsFromBuffer(full);
                if (pad > 0) {
                    Bitmap c = Bitmap.createBitmap(b, 0, 0, w, h);
                    b.recycle();
                    b = c;
                }
                return b;
            } catch (Throwable t) {
                err = "grab: " + t;
                return null;
            }
        }
    }

    /** Ekran goruntusunun ustune mürekkep bitmap'ini (tam opak) cizer. */
    public static Bitmap compose(Bitmap shot, Bitmap ink) {
        Bitmap out = shot.copy(Bitmap.Config.ARGB_8888, true);
        Canvas c = new Canvas(out);
        Paint p = new Paint(Paint.FILTER_BITMAP_FLAG);
        c.drawBitmap(ink, null, new Rect(0, 0, out.getWidth(), out.getHeight()), p);
        return out;
    }

    static void release() {
        MediaProjection p;
        synchronized (LOCK) {
            p = proj;
            proj = null;
            if (last != null) {
                try {
                    last.close();
                } catch (Throwable t) {
                    // onemsiz
                }
                last = null;
            }
            if (vd != null) {
                try {
                    vd.release();
                } catch (Throwable t) {
                    // onemsiz
                }
                vd = null;
            }
            if (reader != null) {
                try {
                    reader.close();
                } catch (Throwable t) {
                    // onemsiz
                }
                reader = null;
            }
            if (ht != null) {
                ht.quitSafely();
                ht = null;
            }
        }
        if (p != null) {
            try {
                p.stop();
            } catch (Throwable t) {
                // onemsiz
            }
        }
    }
}

