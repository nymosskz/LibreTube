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

    fun apply(activity: AppCompatActivity) {
        if (activity !is MainActivity && activity !is SettingsActivity) return
        if (!file(activity).exists()) return
        val bitmap = BitmapFactory.decodeFile(file(activity).path) ?: return

        val color = ThemeHelper.getThemeColor(activity, android.R.attr.colorBackground)
        val overlay = ColorUtils.setAlphaComponent(color, 255 * (100 - opacity()) / 100)
        activity.window.setBackgroundDrawable(CropDrawable(bitmap, overlay))

        val root = activity.findViewById<ViewGroup>(android.R.id.content).getChildAt(0) as? ViewGroup
            ?: return
        root.background = null
        for (i in 0 until root.childCount) {
            val child = root.getChildAt(i)
            if (child is AppBarLayout) {
                child.setBackgroundColor(Color.TRANSPARENT)
                child.statusBarForeground = null
            }
            if (child is BottomNavigationView) child.background?.mutate()?.alpha = 180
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
                    if (!covered) v.background = null
                }
            },
            true
        )
    }

    private class CropDrawable(private val bitmap: Bitmap, overlay: Int) : Drawable() {
        private val paint = Paint(Paint.FILTER_BITMAP_FLAG)
        private val shade = Paint().apply { color = overlay }
        private val matrix = Matrix()

        override fun draw(canvas: Canvas) {
            val scale = maxOf(
                bounds.width().toFloat() / bitmap.width,
                bounds.height().toFloat() / bitmap.height
            )
            matrix.setScale(scale, scale)
            matrix.postTranslate(
                (bounds.width() - bitmap.width * scale) / 2,
                (bounds.height() - bitmap.height * scale) / 2
            )
            canvas.drawBitmap(bitmap, matrix, paint)
            canvas.drawRect(bounds, shade)
        }

        override fun setAlpha(alpha: Int) = Unit
        override fun setColorFilter(colorFilter: ColorFilter?) = Unit

        @Deprecated("Deprecated in Java")
        override fun getOpacity() = PixelFormat.OPAQUE
    }
}
