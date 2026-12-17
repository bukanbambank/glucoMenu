import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api_client.dart';
import '../core/app_theme.dart';
import '../providers/recommendation_provider.dart';
import '../widgets/app_components.dart';
import '../widgets/main_drawer.dart';
import 's5_detail_screen.dart';

class RecommendationScreen extends StatefulWidget {
  final int? recId;
  final bool autoGenerate;

  const RecommendationScreen({
    super.key,
    this.recId,
    this.autoGenerate = false,
  });

  @override
  State<RecommendationScreen> createState() => _RecommendationScreenState();
}

class _RecommendationScreenState extends State<RecommendationScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _checkDisclaimer();
    });
  }

  Future<void> _checkDisclaimer() async {
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;

    final hasSeen = prefs.getBool('has_seen_disclaimer') ?? false;

    if (!hasSeen) {
      await showDialog<void>(
        context: context,
        barrierDismissible: false,
        builder: (dialogCtx) => AlertDialog(
          icon: Container(
            width: 52,
            height: 52,
            decoration: const BoxDecoration(
              color: AppColors.disclaimerBg,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.verified_user_outlined,
              color: AppColors.disclaimerFg,
              size: 28,
            ),
          ),
          title: const Text(
            'Informasi Edukatif',
            textAlign: TextAlign.center,
          ),
          content: const Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                AppStrings.officialDisclaimer,
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontWeight: FontWeight.w600,
                  color: AppColors.textPrimary,
                ),
              ),
              SizedBox(height: 12),
              Text(
                'Sistem menyaring seluruh bahan pangan yang dibatasi pedoman Kemenkes RI dengan toleransi 0 sebelum menyusun kombinasi menu harian Anda.',
                textAlign: TextAlign.center,
              ),
            ],
          ),
          actions: [
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () {
                  prefs.setBool('has_seen_disclaimer', true);
                  Navigator.pop(dialogCtx);
                  final provider = Provider.of<RecommendationProvider>(
                    context,
                    listen: false,
                  );
                  if (widget.recId != null) {
                    provider.loadExistingRecommendation(widget.recId!);
                  } else if (widget.autoGenerate) {
                    provider.generateRecommendation();
                  }
                },
                child: const Text('Saya Mengerti'),
              ),
            ),
          ],
        ),
      );
    } else {
      final recProv =
          Provider.of<RecommendationProvider>(context, listen: false);
      if (widget.recId != null) {
        recProv.loadExistingRecommendation(widget.recId!);
      } else if (recProv.recommendation == null && widget.autoGenerate) {
        recProv.generateRecommendation();
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final recProv = Provider.of<RecommendationProvider>(context);

    return Scaffold(
      key: _scaffoldKey,
      backgroundColor: AppColors.background,
      drawer: const MainDrawer(activeRoute: 'rekomendasi'),
      appBar: AppBar(
        title: const Text('Rekomendasi Hari Ini'),
        leading: IconButton(
          tooltip: 'Buka menu navigasi',
          icon: const Icon(Icons.menu_rounded),
          onPressed: () => _scaffoldKey.currentState?.openDrawer(),
        ),
      ),
      body: recProv.isLoading
          ? _buildLoadingState(recProv.loadingMessage)
          : recProv.errorMessage != null && recProv.recommendation == null
              ? ErrorStateView(
                  message: recProv.errorMessage!,
                  onRetry: () => recProv.generateRecommendation(),
                )
              : recProv.recommendation == null
                  ? _buildEmptyState(recProv)
                  : _buildContent(context, recProv),
    );
  }

  Widget _buildLoadingState(String message) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: ResponsiveBody(
          maxWidth: 400,
          child: AppCard(
            padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 32),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 64,
                  height: 64,
                  decoration: const BoxDecoration(
                    color: AppColors.primarySoft,
                    shape: BoxShape.circle,
                  ),
                  child: const Padding(
                    padding: EdgeInsets.all(16),
                    child: CircularProgressIndicator(
                      strokeWidth: 3,
                      color: AppColors.primaryDark,
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                Semantics(
                  container: true,
                  liveRegion: true,
                  child: Text(
                    message,
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                      color: AppColors.textPrimary,
                    ),
                  ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Menyesuaikan 5 waktu makan berdasarkan kebutuhan gizi harian Anda.',
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 13,
                    color: AppColors.textSecondary,
                    height: 1.45,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildEmptyState(RecommendationProvider recProv) {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: ResponsiveBody(
          maxWidth: 460,
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const DisclaimerBanner(),
              const SizedBox(height: 36),
              EmptyStateView(
                icon: Icons.restaurant_menu_rounded,
                title: 'Belum Ada Rekomendasi Hari Ini',
                subtitle:
                    'Susun 5 waktu makan harian yang seimbang, bebas bahan terlarang Kemenkes RI, dan sesuai kebutuhan kalori Anda.',
                actionLabel: 'Buat Menu Sekarang',
                onAction: () => recProv.generateRecommendation(),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildContent(BuildContext context, RecommendationProvider recProv) {
    final rec = recProv.recommendation!;
    final slots = rec['slots'] as List;
    final recId = rec['rec_id'] as int?;

    final totalEnergi = ((rec['total_energi'] ?? 0) as num).toDouble();
    final totalKh = ((rec['total_karbohidrat'] ?? 0) as num).toDouble();
    final totalProtein = ((rec['total_protein'] ?? 0) as num).toDouble();
    final totalLemak = ((rec['total_lemak'] ?? 0) as num).toDouble();
    final totalSerat = ((rec['total_serat'] ?? 0) as num).toDouble();

    final disclaimerText = rec['disclaimer']?.toString();

    return Column(
      children: [
        Expanded(
          child: ResponsiveBody(
            child: ListView.builder(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 20),
              itemCount: slots.length + 2,
              itemBuilder: (context, index) {
                if (index == 0) {
                  return _buildDailySummaryHeader(
                    context: context,
                    totalEnergi: totalEnergi,
                    kh: totalKh,
                    protein: totalProtein,
                    lemak: totalLemak,
                    serat: totalSerat,
                    slotCount: slots.length,
                  );
                }
                if (index == slots.length + 1) {
                  return Padding(
                    padding: const EdgeInsets.only(top: 4, bottom: 8),
                    child: DisclaimerBanner(text: disclaimerText),
                  );
                }
                final slot = slots[index - 1] as Map<String, dynamic>;
                return _buildSlotCard(slot, recId, recProv);
              },
            ),
          ),
        ),
        _buildFooterActions(recId, recProv),
      ],
    );
  }

  Widget _buildDailySummaryHeader({
    required BuildContext context,
    required double totalEnergi,
    required double kh,
    required double protein,
    required double lemak,
    required double serat,
    required int slotCount,
  }) {
    final isLargeText = MediaQuery.textScalerOf(context).scale(1.0) >= 1.25;

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Container(
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [AppColors.primaryDark, AppColors.primaryDeep],
          ),
          borderRadius: BorderRadius.circular(20),
          boxShadow: [
            BoxShadow(
              color: AppColors.primaryDeep.withValues(alpha: 0.22),
              blurRadius: 14,
              offset: const Offset(0, 5),
            ),
          ],
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Ringkasan $slotCount Waktu Makan',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 13.5,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 10,
                    vertical: 4,
                  ),
                  decoration: BoxDecoration(
                    color: Colors.black.withValues(alpha: 0.22),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    '${totalEnergi.toStringAsFixed(0)} kkal',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 13,
                      fontWeight: FontWeight.w800,
                      fontFeatures: [FontFeature.tabularFigures()],
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            if (isLargeText) ...[
              Row(
                children: [
                  Expanded(child: _HeaderMacroChip(label: 'Karbohidrat', value: '${kh.toStringAsFixed(0)} g')),
                  const SizedBox(width: 8),
                  Expanded(child: _HeaderMacroChip(label: 'Protein', value: '${protein.toStringAsFixed(0)} g')),
                ],
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(child: _HeaderMacroChip(label: 'Lemak', value: '${lemak.toStringAsFixed(0)} g')),
                  const SizedBox(width: 8),
                  Expanded(child: _HeaderMacroChip(label: 'Serat', value: '${serat.toStringAsFixed(1)} g')),
                ],
              ),
            ] else
              Row(
                children: [
                  Expanded(child: _HeaderMacroChip(label: 'KH', value: '${kh.toStringAsFixed(0)} g')),
                  const SizedBox(width: 8),
                  Expanded(child: _HeaderMacroChip(label: 'Protein', value: '${protein.toStringAsFixed(0)} g')),
                  const SizedBox(width: 8),
                  Expanded(child: _HeaderMacroChip(label: 'Lemak', value: '${lemak.toStringAsFixed(0)} g')),
                  const SizedBox(width: 8),
                  Expanded(child: _HeaderMacroChip(label: 'Serat', value: '${serat.toStringAsFixed(1)} g')),
                ],
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildSlotCard(
    Map<String, dynamic> slot,
    int? recId,
    RecommendationProvider recProv,
  ) {
    final items = slot['items'] as List;
    final imageUrl = slot['slot_image_url'] as String?;
    final fullImageUrl = (imageUrl != null && imageUrl.isNotEmpty)
        ? '${ApiClient.baseUrl}$imageUrl'
        : null;
    final slotKey = slot['slot_name'] as String;
    final slotTitle = AppFormatters.slotLabel(slotKey);
    final slotShare = AppFormatters.slotEnergyShare(slotKey);
    final slotIcon = AppFormatters.slotIcon(slotKey);
    final slotEnergi = (slot['slot_energi'] as num).toDouble();

    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: AppCard(
        padding: EdgeInsets.zero,
        radius: 20,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Gambar Slot / Placeholder Fail-safe
            ClipRRect(
              borderRadius: const BorderRadius.vertical(top: Radius.circular(19)),
              child: fullImageUrl != null
                  ? Semantics(
                      label: 'Ilustrasi menu $slotTitle',
                      image: true,
                      child: Image.network(
                        fullImageUrl,
                        height: 176,
                        width: double.infinity,
                        fit: BoxFit.cover,
                        errorBuilder: (_, __, ___) =>
                            _buildImagePlaceholder(recId, slotKey, recProv),
                      ),
                    )
                  : _buildImagePlaceholder(recId, slotKey, recProv),
            ),

            Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Header Slot & Kalori
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.center,
                    children: [
                      Container(
                        width: 38,
                        height: 38,
                        decoration: BoxDecoration(
                          color: AppColors.primarySoft,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Icon(
                          slotIcon,
                          color: AppColors.primaryDark,
                          size: 20,
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              slotTitle,
                              style: const TextStyle(
                                fontWeight: FontWeight.w800,
                                fontSize: 16,
                                color: AppColors.textPrimary,
                              ),
                            ),
                            if (slotShare.isNotEmpty)
                              Text(
                                'Porsi $slotShare',
                                style: const TextStyle(
                                  fontSize: 12,
                                  color: AppColors.textMuted,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                          ],
                        ),
                      ),
                      StatusPill(
                        label: '${slotEnergi.toStringAsFixed(0)} kkal',
                        fg: AppColors.calorieFg,
                        bg: AppColors.calorieBg,
                        border: AppColors.calorieBorder,
                        icon: Icons.local_fire_department_rounded,
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),

                  // Daftar Komponen Bahan
                  Wrap(
                    spacing: 6,
                    runSpacing: 6,
                    children: items.map((item) {
                      final name = (item['nama_bahan'] ?? '').toString();
                      return Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 10,
                          vertical: 5,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.surfaceMuted,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: AppColors.border),
                        ),
                        child: Text(
                          name,
                          style: const TextStyle(
                            fontSize: 13,
                            color: AppColors.textPrimary,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 16),

                  // Tombol Aksi
                  Row(
                    children: [
                      Expanded(
                        child: Semantics(
                          label: 'Lihat detail menu $slotTitle',
                          button: true,
                          child: OutlinedButton.icon(
                            onPressed: recId == null
                                ? null
                                : () {
                                    Navigator.push(
                                      context,
                                      MaterialPageRoute(
                                        builder: (context) => DetailScreen(
                                          slotData: slot,
                                          recId: recId,
                                        ),
                                      ),
                                    );
                                  },
                            icon: const Icon(Icons.visibility_outlined, size: 18),
                            label: const Text('Detail'),
                          ),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Semantics(
                          label: 'Ganti menu $slotTitle',
                          button: true,
                          child: ElevatedButton.icon(
                            onPressed: recId == null
                                ? null
                                : () => recProv.regenerateSlot(recId, slotKey),
                            icon: const Icon(Icons.swap_horiz_rounded, size: 18),
                            label: const Text('Ganti Menu'),
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildImagePlaceholder(
    int? recId,
    String slotName,
    RecommendationProvider recProv,
  ) {
    final isGenerating = recProv.generatingSlotName == slotName;
    final slotTitle = AppFormatters.slotLabel(slotName);

    return Semantics(
      button: true,
      label: isGenerating
          ? 'Sedang membuat ilustrasi menu $slotTitle'
          : 'Ketuk untuk membuat ilustrasi menu $slotTitle',
      child: Material(
        color: Colors.transparent,
        child: Ink(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: [AppColors.surfaceMuted, AppColors.primarySoft],
            ),
          ),
          child: InkWell(
            onTap: (recId == null || isGenerating)
                ? null
                : () async {
                    final success =
                        await recProv.generateSlotImage(recId, slotName);
                    if (!success && mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text(
                            recProv.errorMessage ??
                                'Gagal membuat ilustrasi menu',
                          ),
                          backgroundColor: AppColors.error,
                        ),
                      );
                    }
                  },
            child: ExcludeSemantics(
              child: ConstrainedBox(
                constraints: const BoxConstraints(minHeight: 156),
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Center(
                    child: isGenerating
                        ? const Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              SizedBox(
                                width: 28,
                                height: 28,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2.6,
                                  color: AppColors.primaryDark,
                                ),
                              ),
                              SizedBox(height: 10),
                              Text(
                                'Sedang menyiapkan ilustrasi menu...',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: AppColors.primaryDark,
                                  fontSize: 13,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          )
                        : Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(
                                  color: AppColors.surface,
                                  shape: BoxShape.circle,
                                  border: Border.all(
                                    color: AppColors.primaryBorder,
                                  ),
                                ),
                                child: const Icon(
                                  Icons.add_photo_alternate_outlined,
                                  size: 28,
                                  color: AppColors.primaryDark,
                                ),
                              ),
                              const SizedBox(height: 10),
                              const Text(
                                'Ketuk untuk buat ilustrasi menu',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: AppColors.primaryDark,
                                  fontSize: 13,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFooterActions(int? recId, RecommendationProvider recProv) {
    return SafeArea(
      top: false,
      child: Container(
        padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
        decoration: BoxDecoration(
          color: AppColors.surface,
          border: const Border(top: BorderSide(color: AppColors.border)),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.04),
              blurRadius: 10,
              offset: const Offset(0, -3),
            ),
          ],
        ),
        child: ResponsiveBody(
          child: Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: recId == null
                      ? null
                      : () {
                          showDialog<void>(
                            context: context,
                            builder: (ctx) => AlertDialog(
                              title: const Text('Buat Ulang Semua'),
                              content: const Text(
                                'Apakah Anda yakin ingin membuat ulang seluruh 5 slot menu dari awal?',
                              ),
                              actions: [
                                TextButton(
                                  onPressed: () => Navigator.pop(ctx),
                                  child: const Text('Batal'),
                                ),
                                TextButton(
                                  onPressed: () {
                                    Navigator.pop(ctx);
                                    recProv.regenerateAll(recId);
                                  },
                                  style: TextButton.styleFrom(
                                    foregroundColor: AppColors.error,
                                  ),
                                  child: const Text('Ya, Buat Ulang'),
                                ),
                              ],
                            ),
                          );
                        },
                  icon: const Icon(Icons.refresh_rounded, size: 18),
                  label: const Text('Buat Ulang'),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: ElevatedButton.icon(
                  onPressed: recId == null
                      ? null
                      : () async {
                          final success =
                              await recProv.saveRecommendation(recId);
                          if (success && mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                content: Text('Rekomendasi berhasil disimpan!'),
                                backgroundColor: AppColors.primaryDark,
                              ),
                            );
                          }
                        },
                  icon: const Icon(Icons.bookmark_added_outlined, size: 18),
                  label: const Text('Simpan'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _HeaderMacroChip extends StatelessWidget {
  final String label;
  final String value;

  const _HeaderMacroChip({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 6),
      decoration: BoxDecoration(
        color: Colors.black.withValues(alpha: 0.2),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 11.5,
              fontWeight: FontWeight.w500,
            ),
          ),
          const SizedBox(height: 2),
          FittedBox(
            fit: BoxFit.scaleDown,
            child: Text(
              value,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 13.5,
                fontWeight: FontWeight.w800,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
