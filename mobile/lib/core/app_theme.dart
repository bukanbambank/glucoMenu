import 'package:flutter/material.dart';

/// Palet warna terpusat GlucoMenu ("Calm Botanical Health").
/// Dirancang untuk keterbacaan tinggi (WCAG AA) bagi pengguna dewasa.
class AppColors {
  AppColors._();

  // Brand
  static const Color primary = Color(0xFF0F9D58);
  static const Color primaryDark = Color(0xFF0B7A43);
  static const Color primaryDeep = Color(0xFF065F33);
  static const Color primarySoft = Color(0xFFE8F7EF);
  static const Color primaryBorder = Color(0xFFB7E4CA);

  // Neutral / Surface
  static const Color background = Color(0xFFF5F8F6);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color surfaceMuted = Color(0xFFF0F4F2);
  static const Color border = Color(0xFFE1E8E4);
  static const Color inputBorder = Color(0xFF7F8C85);
  static const Color textPrimary = Color(0xFF111827);
  static const Color textSecondary = Color(0xFF4B5563);
  static const Color textMuted = Color(0xFF596370);

  // Nutrition & Semantic
  static const Color calorieFg = Color(0xFF92400E);
  static const Color calorieBg = Color(0xFFFEF3C7);
  static const Color calorieBorder = Color(0xFFFDE68A);

  static const Color carb = Color(0xFF0F9D58);
  static const Color protein = Color(0xFF0D9488);
  static const Color fat = Color(0xFFB45309);
  static const Color fiber = Color(0xFF15803D);

  static const Color aiFg = Color(0xFF4338CA);
  static const Color aiBg = Color(0xFFEEF2FF);
  static const Color aiBorder = Color(0xFFC7D2FE);

  static const Color disclaimerFg = Color(0xFF92400E);
  static const Color disclaimerBg = Color(0xFFFFFBEB);
  static const Color disclaimerBorder = Color(0xFFFDE68A);

  static const Color infoFg = Color(0xFF1E40AF);
  static const Color infoBg = Color(0xFFEFF6FF);
  static const Color infoBorder = Color(0xFFBFDBFE);

  static const Color error = Color(0xFFB91C1C);
  static const Color errorBg = Color(0xFFFEF2F2);
  static const Color errorBorder = Color(0xFFFECACA);
}

class AppStrings {
  AppStrings._();

  /// Teks disclaimer resmi FR-17 (AGENTS.md §3.6).
  static const String officialDisclaimer =
      "Aplikasi ini bersifat edukatif dan mengacu pada pedoman Kemenkes RI. "
      "Bukan pengganti konsultasi dokter atau ahli gizi.";
}

/// Helper metadata 5 slot makan (OQ-1: 5 slot FIX) & label nutrisi.
class AppFormatters {
  AppFormatters._();

  static const List<String> slotOrder = [
    'sarapan',
    'camilan_pagi',
    'makan_siang',
    'camilan_sore',
    'makan_malam',
  ];

  static String slotLabel(String raw) {
    switch (raw.toLowerCase().trim()) {
      case 'sarapan':
        return 'Sarapan';
      case 'camilan_pagi':
        return 'Camilan Pagi';
      case 'makan_siang':
        return 'Makan Siang';
      case 'camilan_sore':
        return 'Camilan Sore';
      case 'makan_malam':
        return 'Makan Malam';
      default:
        return raw
            .replaceAll('_', ' ')
            .split(' ')
            .where((w) => w.isNotEmpty)
            .map((w) => '${w[0].toUpperCase()}${w.substring(1).toLowerCase()}')
            .join(' ');
    }
  }

  static String slotEnergyShare(String raw) {
    switch (raw.toLowerCase().trim()) {
      case 'sarapan':
        return '20% harian';
      case 'camilan_pagi':
        return '10% harian';
      case 'makan_siang':
        return '30% harian';
      case 'camilan_sore':
        return '15% harian';
      case 'makan_malam':
        return '25% harian';
      default:
        return '';
    }
  }

  static IconData slotIcon(String raw) {
    switch (raw.toLowerCase().trim()) {
      case 'sarapan':
        return Icons.wb_sunny_outlined;
      case 'camilan_pagi':
        return Icons.local_cafe_outlined;
      case 'makan_siang':
        return Icons.lunch_dining_outlined;
      case 'camilan_sore':
        return Icons.coffee_outlined;
      case 'makan_malam':
        return Icons.dinner_dining_outlined;
      default:
        return Icons.restaurant_outlined;
    }
  }

  static String categoryLabel(String? raw) {
    if (raw == null || raw.trim().isEmpty) return 'Umum';
    switch (raw.toLowerCase().trim()) {
      case 'makanan_pokok':
      case 'makanan pokok':
        return 'Makanan Pokok';
      case 'sumber_protein':
      case 'sumber protein':
        return 'Sumber Protein';
      case 'sayur':
        return 'Sayur';
      case 'buah':
        return 'Buah';
      case 'camilan':
        return 'Camilan';
      default:
        return raw
            .replaceAll('_', ' ')
            .split(' ')
            .where((w) => w.isNotEmpty)
            .map((w) => '${w[0].toUpperCase()}${w.substring(1).toLowerCase()}')
            .join(' ');
    }
  }

  static String activityLabel(String? raw) {
    switch ((raw ?? '').toLowerCase().trim()) {
      case 'ringan':
        return 'Ringan';
      case 'sedang':
        return 'Sedang';
      case 'berat':
        return 'Berat';
      default:
        return '-';
    }
  }

  /// Pasangan warna semantik status IMT dengan kontras ≥ 4.5:1.
  static ({Color fg, Color bg, Color border}) imtColors(String? klasifikasi) {
    final lower = (klasifikasi ?? '').toLowerCase();
    if (lower.contains('kurang')) {
      return (
        fg: const Color(0xFF9A3412),
        bg: const Color(0xFFFFEDD5),
        border: const Color(0xFFFED7AA),
      );
    }
    if (lower.contains('normal')) {
      return (
        fg: const Color(0xFF166534),
        bg: const Color(0xFFDCFCE7),
        border: const Color(0xFFBBF7D0),
      );
    }
    if (lower.contains('lebih')) {
      return (
        fg: const Color(0xFF92400E),
        bg: const Color(0xFFFEF3C7),
        border: const Color(0xFFFDE68A),
      );
    }
    if (lower.contains('obesitas')) {
      return (
        fg: const Color(0xFF991B1B),
        bg: const Color(0xFFFEE2E2),
        border: const Color(0xFFFECACA),
      );
    }
    return (
      fg: AppColors.textSecondary,
      bg: AppColors.surfaceMuted,
      border: AppColors.border,
    );
  }

  static String initials(String name) {
    final parts = name.trim().split(RegExp(r'\s+')).where((e) => e.isNotEmpty).toList();
    if (parts.isEmpty) return 'G';
    if (parts.length == 1) return parts.first[0].toUpperCase();
    return '${parts.first[0]}${parts[1][0]}'.toUpperCase();
  }
}

class AppTheme {
  AppTheme._();

  static ThemeData get lightTheme {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: AppColors.primary,
      primary: AppColors.primaryDark,
      onPrimary: Colors.white,
      secondary: AppColors.protein,
      onSecondary: Colors.white,
      surface: AppColors.surface,
      onSurface: AppColors.textPrimary,
      error: AppColors.error,
      onError: Colors.white,
      brightness: Brightness.light,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: AppColors.background,
      appBarTheme: const AppBarTheme(
        backgroundColor: AppColors.surface,
        foregroundColor: AppColors.textPrimary,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        scrolledUnderElevation: 1,
        shadowColor: Color(0x14000000),
        centerTitle: true,
        titleTextStyle: TextStyle(
          color: AppColors.textPrimary,
          fontSize: 18,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.2,
        ),
        iconTheme: IconThemeData(color: AppColors.textPrimary),
      ),
      cardTheme: CardThemeData(
        color: AppColors.surface,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(18),
          side: const BorderSide(color: AppColors.border),
        ),
      ),
      dividerTheme: const DividerThemeData(
        color: AppColors.border,
        thickness: 1,
        space: 1,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: AppColors.surfaceMuted,
        hintStyle: const TextStyle(color: AppColors.textMuted, fontSize: 14),
        labelStyle: const TextStyle(color: AppColors.textSecondary, fontSize: 14),
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.inputBorder),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.inputBorder),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.primaryDark, width: 1.6),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.error),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: AppColors.error, width: 1.6),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.primaryDark,
          foregroundColor: Colors.white,
          disabledBackgroundColor: AppColors.border,
          disabledForegroundColor: AppColors.textMuted,
          minimumSize: const Size(48, 52),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          elevation: 0,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          textStyle: const TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.1,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.primaryDark,
          minimumSize: const Size(48, 48),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          side: const BorderSide(color: AppColors.primaryDark, width: 1.2),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
          textStyle: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: AppColors.primaryDark,
          minimumSize: const Size(48, 48),
          textStyle: const TextStyle(
            fontSize: 14,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
      dialogTheme: DialogThemeData(
        backgroundColor: AppColors.surface,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        titleTextStyle: const TextStyle(
          color: AppColors.textPrimary,
          fontSize: 18,
          fontWeight: FontWeight.w700,
        ),
        contentTextStyle: const TextStyle(
          color: AppColors.textSecondary,
          fontSize: 14,
          height: 1.5,
        ),
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        contentTextStyle: const TextStyle(
          color: Colors.white,
          fontSize: 14,
          fontWeight: FontWeight.w500,
        ),
      ),
    );
  }
}
