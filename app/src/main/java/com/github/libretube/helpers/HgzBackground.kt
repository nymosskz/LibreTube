package com.github.libretube.helpers

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.ColorFilter
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.PixelFormat
import android.graphics.drawable.Drawable
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import androidx.appcompat.app.AppCompatActivity
import androidx.core.graphics.ColorUtils
import androidx.fragment.app.DialogFragment
import androidx.fragment.app.Fragment
import androidx.fragment.app.FragmentManager
import com.github.libretube.ui.activities.AboutActivity
import com.github.libretube.ui.activities.HelpActivity
import com.github.libretube.ui.activities.MainActivity
import com.github.libretube.ui.activities.SettingsActivity
import com.github.libretube.ui.fragments.AudioPlayerFragment
import com.github.libretube.ui.fragments.PlayerFragment
import com.google.android.material.appbar.AppBarLayout
import com.google.android.material.bottomnavigation.BottomNavigationView
import java.io.File

object HgzBackground {
    fun file(context: Context) = File(context.filesDir, "hgz_fondo.jpg")

    fun opacity() = PreferenceHelper.getString("hgz_fondo_opacidad", "40").toIntOrNull() ?: 40

    private fun number(key: String, default: Int) =
        PreferenceHelper.getString(key, default.toString()).toIntOrNull() ?: default

    fun zoom() = number("hgz_fondo_zoom", 100)
    fun posX() = number("hgz_fondo_x", 50)
    fun posY() = number("hgz_fondo_y", 50)

    private fun clearBars(view: View) {
        if (view is AppBarLayout) {
            view.setBackgroundColor(Color.TRANSPARENT)
            view.statusBarForeground = null
        }
        if (view is ViewGroup) {
            for (i in 0 until view.childCount) clearBars(view.getChildAt(i))
        }
    }

    fun tint(context: Context, lift: Float = 0f): Int {
        val hsv = FloatArray(3)
        Color.colorToHSV(ThemeHelper.getCustomColor(), hsv)
        if (ThemeHelper.isDarkMode(context)) {
            hsv[1] = hsv[1] * 0.95f
            hsv[2] = hsv[2] * 0.28f + lift
        } else {
            hsv[1] = hsv[1] * (0.10f + lift)
            hsv[2] = 0.99f
        }
        return Color.HSVToColor(hsv)
    }

    fun apply(activity: AppCompatActivity) {
        val allowed = activity is MainActivity || activity is SettingsActivity ||
            activity is AboutActivity || activity is HelpActivity
        if (!allowed) return
        val bitmap = if (file(activity).exists()) {
            BitmapFactory.decodeFile(file(activity).path)
        } else {
            null
        }
        val pure = PreferenceHelper.getBoolean(
            com.github.libretube.constants.PreferenceKeys.PURE_THEME,
            false
        )
        if (bitmap == null && pure) return

        val color = if (pure) {
            ThemeHelper.getThemeColor(activity, android.R.attr.colorBackground)
        } else {
            tint(activity)
        }
        val overlay = ColorUtils.setAlphaComponent(color, 255 * (100 - opacity()) / 100)
        activity.window.setBackgroundDrawable(
            if (bitmap != null) {
                CropDrawable(bitmap, overlay, zoom(), posX(), posY())
            } else {
                android.graphics.drawable.ColorDrawable(color)
            }
        )

        val root = activity.findViewById<ViewGroup>(android.R.id.content).getChildAt(0) as? ViewGroup
            ?: return
        root.background = null
        for (i in 0 until root.childCount) {
            val child = root.getChildAt(i)
            if (child is AppBarLayout) {
                child.setBackgroundColor(Color.TRANSPARENT)
                child.statusBarForeground = null
            }
            if (child is BottomNavigationView) {
                if (!pure) child.setBackgroundColor(tint(activity, 0.05f))
                if (bitmap != null) child.background?.mutate()?.alpha = 180
            }
        }

        activity.supportFragmentManager.registerFragmentLifecycleCallbacks(
            object : FragmentManager.FragmentLifecycleCallbacks() {
                override fun onFragmentViewCreated(
                    fm: FragmentManager,
                    f: Fragment,
                    v: View,
                    savedInstanceState: Bundle?
                ) {
                    val covered = generateSequence(f) { it.parentFragment }.any {
                        it is DialogFragment || it is PlayerFragment || it is AudioPlayerFragment
                    }
                    if (!covered) {
                        v.background = null
                        clearBars(v)
                    }
                }
            },
            true
        )
    }

    class CropDrawable(
        private val bitmap: Bitmap,
        overlay: Int,
        var zoom: Int,
        var posX: Int,
        var posY: Int
    ) : Drawable() {
        private val paint = Paint(Paint.FILTER_BITMAP_FLAG)
        private val shade = Paint().apply { color = overlay }
        private val matrix = Matrix()

        override fun draw(canvas: Canvas) {
            val scale = maxOf(
                bounds.width().toFloat() / bitmap.width,
                bounds.height().toFloat() / bitmap.height
            ) * zoom / 100f
            matrix.setScale(scale, scale)
            matrix.postTranslate(
                (bounds.width() - bitmap.width * scale) * posX / 100f,
                (bounds.height() - bitmap.height * scale) * posY / 100f
            )
            canvas.save()
            canvas.clipRect(bounds)
            canvas.drawBitmap(bitmap, matrix, paint)
            canvas.drawRect(bounds, shade)
            canvas.restore()
        }

        fun setShade(color: Int) {
            shade.color = color
            invalidateSelf()
        }

        override fun setAlpha(alpha: Int) = Unit
        override fun setColorFilter(colorFilter: ColorFilter?) = Unit

        @Deprecated("Deprecated in Java")
        override fun getOpacity() = PixelFormat.OPAQUE
    }
}
