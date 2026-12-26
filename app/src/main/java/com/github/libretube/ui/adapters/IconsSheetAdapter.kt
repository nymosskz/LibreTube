package com.github.libretube.ui.adapters

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.recyclerview.widget.RecyclerView
import com.github.libretube.R
import com.github.libretube.constants.PreferenceKeys
import com.github.libretube.databinding.AppIconItemBinding
import com.github.libretube.helpers.PreferenceHelper
import com.github.libretube.helpers.ThemeHelper
import com.github.libretube.ui.viewholders.IconsSheetViewHolder

class IconsSheetAdapter : RecyclerView.Adapter<IconsSheetViewHolder>() {
    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): IconsSheetViewHolder {
        val binding = AppIconItemBinding.inflate(LayoutInflater.from(parent.context), parent, false)
        return IconsSheetViewHolder(binding)
    }

    override fun getItemCount() = availableIcons.size

    override fun onBindViewHolder(holder: IconsSheetViewHolder, position: Int) {
        val appIcon = availableIcons[position]
        holder.binding.apply {
            iconIV.setImageResource(appIcon.iconResource)
            iconName.text = root.context.getString(appIcon.nameResource)
            root.setOnClickListener {
                PreferenceHelper.putString(PreferenceKeys.APP_ICON, appIcon.activityAlias)
                ThemeHelper.changeIcon(root.context, appIcon.activityAlias)
            }
        }
    }

    companion object {
        sealed class AppIcon(
            @StringRes val nameResource: Int,
            @DrawableRes val iconResource: Int,
            val activityAlias: String
        ) {
            object Default :
                AppIcon(R.string.defaultIcon, R.mipmap.ic_launcher, "Default")

            object Hgz_cromo : AppIcon(R.string.hgz_icon_cromo, R.mipmap.hgz_cromo, "IconHgz_cromo")
            object Hgz_grafiti : AppIcon(R.string.hgz_icon_grafiti, R.mipmap.hgz_grafiti, "IconHgz_grafiti")
            object Hgz_oro : AppIcon(R.string.hgz_icon_oro, R.mipmap.hgz_oro, "IconHgz_oro")
            object Hgz_arcoiris : AppIcon(R.string.hgz_icon_arcoiris, R.mipmap.hgz_arcoiris, "IconHgz_arcoiris")
            object Hgz_neon : AppIcon(R.string.hgz_icon_neon, R.mipmap.hgz_neon, "IconHgz_neon")
            object Hgz_claro : AppIcon(R.string.hgz_icon_claro, R.mipmap.hgz_claro, "IconHgz_claro")
            object Hgz_sakura : AppIcon(R.string.hgz_icon_sakura, R.mipmap.hgz_sakura, "IconHgz_sakura")
            object Hgz_galaxia : AppIcon(R.string.hgz_icon_galaxia, R.mipmap.hgz_galaxia, "IconHgz_galaxia")
            object Hgz_piedra : AppIcon(R.string.hgz_icon_piedra, R.mipmap.hgz_piedra, "IconHgz_piedra")
            object Hgz_vinilo : AppIcon(R.string.hgz_icon_vinilo, R.mipmap.hgz_vinilo, "IconHgz_vinilo")
            object Hgz_luna : AppIcon(R.string.hgz_icon_luna, R.mipmap.hgz_luna, "IconHgz_luna")
            object Hgz_aurora : AppIcon(R.string.hgz_icon_aurora, R.mipmap.hgz_aurora, "IconHgz_aurora")
            object Hgz_anillo : AppIcon(R.string.hgz_icon_anillo, R.mipmap.hgz_anillo, "IconHgz_anillo")
        }

        val availableIcons = listOf(
            AppIcon.Default,
            AppIcon.Hgz_cromo,
            AppIcon.Hgz_grafiti,
            AppIcon.Hgz_oro,
            AppIcon.Hgz_arcoiris,
            AppIcon.Hgz_neon,
            AppIcon.Hgz_claro,
            AppIcon.Hgz_sakura,
            AppIcon.Hgz_galaxia,
            AppIcon.Hgz_piedra,
            AppIcon.Hgz_vinilo,
            AppIcon.Hgz_luna,
            AppIcon.Hgz_aurora,
            AppIcon.Hgz_anillo
        )
    }
}
