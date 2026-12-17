import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/api_client.dart';
import '../core/app_theme.dart';
import '../providers/recommendation_provider.dart';
import '../widgets/app_components.dart';

class DetailScreen extends StatelessWidget {
  final Map<String, dynamic> slotData;
  final int? recId;

  const DetailScreen({super.key, required this.slotData, required this.recId});

  @override
  Widget build(BuildContext context) {
    final recProv = Provider.of<RecommendationProvider>(context);
    final currentSlot = (recProv.recommendation?['slots'] as List?)?.firstWhere(
          (s) => s['slot_name'] == slotData['slot_name'],
          orElse: () => slotData,
        ) as Map<String, dynamic>? ??
        slotData;

    final rawImageUrl = currentSlot['slot_image_url'] as String?;
    final imageUrl = (rawImageUrl != null && rawImageUrl.isNotEmpty)
        ? '${ApiClient.baseUrl}$rawImageUrl'
        : null;
    final slotKey = currentSlot['slot_name'] as String;
    final slotTitle = AppFormatters.slotLabel(slotKey);
    final slotShare = AppFormatters.slotEnergyShare(slotKey);
    final explanation = currentSlot['slot_explanation'] as String?;

    final displayExplanation = (explanation != null && explanation.isNotEmpty)
        ? explanation
        : 'Menu ini disusun untuk memenuhi porsi energi dan serat sesuai kebutuhan gizi harian Anda berdasarkan pedoman Kemenkes RI.';

    final items = currentSlot['items'] as List;
    final slotEnergi = ((currentSlot['slot_energi'] ?? 0) as num).toDouble();
    final slotKh = ((currentSlot['slot_karbohidrat'] ?? 0) as num).toDouble();
    final slotProtein = ((currentSlot['slot_protein'] ?? 0) as num).toDouble();
    final slotLemak = ((currentSlot['slot_lemak'] ?? 0) as num).toDouble();
    final slotSerat = ((currentSlot['slot_serat'] ?? 0) as num).toDouble();
    final slotNatrium = ((currentSlot['slot_natrium'] ?? 0) as num).toDouble();

    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        leading: const BackButton(),
        title: Text('Detail $slotTitle'),
      ),
      body: SingleChildScrollView(
        child: ResponsiveBody(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // 1. Gambar Ilustrasi Menu
              if (imageUrl != null && imageUrl.isNotEmpty)
                Semantics(
                  label: 'Ilustrasi hidangan $slotTitle',
                  image: true,
                  child: Image.network(
                    imageUrl,
                    height: 240,
                    width: double.infinity,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) =>
                        _buildPlaceholder(context, recId, slotKey, recProv),
                  ),
                )
              else
                _buildPlaceholder(context, recId, slotKey, recProv),

              Padding(
                padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // 2. Header Slot & Energi
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                slotTitle,
                                style: const TextStyle(
                                  fontSize: 24,
                                  fontWeight: FontWeight.w800,
                                  color: AppColors.textPrimary,
                                  letterSpacing: -0.4,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Text(
                                '${items.length} komponen pangan${slotShare.isNotEmpty ? ' • $slotShare' : ''}',
                                style: const TextStyle(
                                  fontSize: 13.5,
                                  color: AppColors.textSecondary,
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
                    const SizedBox(height: 22),

                    // 3. Komposisi Bahan & Porsi Kualitatif URT (OQ-6: tanpa angka gram)
                    const Text(
                      'Komposisi & Porsi Menu',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w800,
                        color: AppColors.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 10),
                    AppCard(
                      padding: EdgeInsets.zero,
                      radius: 16,
                      child: ListView.separated(
                        shrinkWrap: true,
                        physics: const NeverScrollableScrollPhysics(),
                        itemCount: items.length,
                        separatorBuilder: (_, __) => const Divider(height: 1),
                        itemBuilder: (context, index) {
                          final item = items[index] as Map<String, dynamic>;
                          // OQ-6: tampilkan porsi kualitatif URT, bukan gram mentah
                          final rawPortion = item['portion_display']?.toString().trim();
                          final portionText =
                              (rawPortion != null && rawPortion.isNotEmpty)
                                  ? rawPortion
                                  : '1 porsi';
                          final category =
                              AppFormatters.categoryLabel(item['kategori_menu']?.toString());

                          return MergeSemantics(
                            child: Padding(
                              padding: const EdgeInsets.symmetric(
                                horizontal: 16,
                                vertical: 12,
                              ),
                              child: Row(
                                children: [
                                  Container(
                                    width: 38,
                                    height: 38,
                                    decoration: BoxDecoration(
                                      color: AppColors.primarySoft,
                                      borderRadius: BorderRadius.circular(10),
                                    ),
                                    child: const Icon(
                                      Icons.restaurant_outlined,
                                      size: 18,
                                      color: AppColors.primaryDark,
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          (item['nama_bahan'] ?? '').toString(),
                                          style: const TextStyle(
                                            fontWeight: FontWeight.w600,
                                            fontSize: 14.5,
                                            color: AppColors.textPrimary,
                                          ),
                                        ),
                                        const SizedBox(height: 2),
                                        Text(
                                          category,
                                          style: const TextStyle(
                                            color: AppColors.textMuted,
                                            fontSize: 12.5,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  const SizedBox(width: 10),
                                  Flexible(
                                    child: StatusPill(
                                      label: portionText,
                                      fg: AppColors.primaryDark,
                                      bg: AppColors.primarySoft,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          );
                        },
                      ),
                    ),
                    const SizedBox(height: 22),

                    // 4. Penjelasan Gizi (FR-14)
                    const Row(
                      children: [
                        Icon(
                          Icons.auto_awesome_rounded,
                          color: AppColors.aiFg,
                          size: 20,
                        ),
                        SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'Penjelasan Gizi',
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w800,
                              color: AppColors.textPrimary,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Container(
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: AppColors.aiBg,
                        borderRadius: BorderRadius.circular(16),
                        border: Border.all(color: AppColors.aiBorder),
                      ),
                      child: Text(
                        displayExplanation,
                        style: const TextStyle(
                          height: 1.55,
                          fontSize: 14,
                          color: AppColors.textPrimary,
                        ),
                      ),
                    ),
                    const SizedBox(height: 22),

                    // 5. Informasi Gizi Lengkap
                    const Text(
                      'Informasi Gizi Slot',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w800,
                        color: AppColors.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 10),
                    AppCard(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 18,
                        vertical: 8,
                      ),
                      radius: 16,
                      child: Column(
                        children: [
                          _NutritionRow(
                            label: 'Karbohidrat',
                            value: slotKh,
                            unit: 'g',
                            color: AppColors.carb,
                          ),
                          const Divider(height: 1),
                          _NutritionRow(
                            label: 'Protein',
                            value: slotProtein,
                            unit: 'g',
                            color: AppColors.protein,
                          ),
                          const Divider(height: 1),
                          _NutritionRow(
                            label: 'Lemak',
                            value: slotLemak,
                            unit: 'g',
                            color: AppColors.fat,
                          ),
                          const Divider(height: 1),
                          _NutritionRow(
                            label: 'Serat',
                            value: slotSerat,
                            unit: 'g',
                            color: AppColors.fiber,
                          ),
                          const Divider(height: 1),
                          _NutritionRow(
                            label: 'Natrium',
                            value: slotNatrium,
                            unit: 'mg',
                            color: AppColors.textSecondary,
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 26),

                    // 6. Tombol Ganti Menu Slot Ini
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: recId == null
                            ? null
                            : () {
                                showDialog<void>(
                                  context: context,
                                  builder: (ctx) => AlertDialog(
                                    title: Text('Ganti Menu $slotTitle'),
                                    content: const Text(
                                      'Apakah Anda yakin ingin mengganti kombinasi menu khusus untuk waktu makan ini?',
                                    ),
                                    actions: [
                                      TextButton(
                                        onPressed: () => Navigator.pop(ctx),
                                        child: const Text('Batal'),
                                      ),
                                      TextButton(
                                        onPressed: () async {
                                          Navigator.pop(ctx);
                                          final prov =
                                              Provider.of<RecommendationProvider>(
                                            context,
                                            listen: false,
                                          );
                                          Navigator.pop(context);
                                          await prov.regenerateSlot(
                                            recId!,
                                            slotKey,
                                          );
                                        },
                                        child: const Text('Ya, Ganti'),
                                      ),
                                    ],
                                  ),
                                );
                              },
                        icon: const Icon(Icons.swap_horiz_rounded),
                        label: const Text('Ganti Menu Ini Saja'),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildPlaceholder(
    BuildContext context,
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
                    if (!success && context.mounted) {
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
                constraints: const BoxConstraints(minHeight: 220),
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Center(
                    child: isGenerating
                        ? const Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              SizedBox(
                                width: 32,
                                height: 32,
                                child: CircularProgressIndicator(
                                  strokeWidth: 3,
                                  color: AppColors.primaryDark,
                                ),
                              ),
                              SizedBox(height: 12),
                              Text(
                                'Sedang menyiapkan ilustrasi menu...',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: AppColors.primaryDark,
                                  fontSize: 13.5,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                            ],
                          )
                        : Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Container(
                                padding: const EdgeInsets.all(14),
                                decoration: BoxDecoration(
                                  color: AppColors.surface,
                                  shape: BoxShape.circle,
                                  border: Border.all(
                                    color: AppColors.primaryBorder,
                                  ),
                                ),
                                child: const Icon(
                                  Icons.add_photo_alternate_outlined,
                                  size: 36,
                                  color: AppColors.primaryDark,
                                ),
                              ),
                              const SizedBox(height: 12),
                              const Text(
                                'Ketuk untuk buat ilustrasi menu',
                                textAlign: TextAlign.center,
                                style: TextStyle(
                                  color: AppColors.primaryDark,
                                  fontSize: 14,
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
}

class _NutritionRow extends StatelessWidget {
  final String label;
  final double value;
  final String unit;
  final Color color;

  const _NutritionRow({
    required this.label,
    required this.value,
    required this.unit,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return MergeSemantics(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 12),
        child: Row(
          children: [
            Container(
              width: 10,
              height: 10,
              decoration: BoxDecoration(color: color, shape: BoxShape.circle),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                label,
                style: const TextStyle(
                  fontSize: 14.5,
                  color: AppColors.textSecondary,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
            Text(
              '${value.toStringAsFixed(1)} $unit',
              style: const TextStyle(
                fontWeight: FontWeight.w700,
                fontSize: 14.5,
                color: AppColors.textPrimary,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
