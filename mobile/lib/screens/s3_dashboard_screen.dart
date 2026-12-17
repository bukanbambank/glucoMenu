import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/dashboard_provider.dart';
import '../widgets/app_components.dart';
import '../widgets/main_drawer.dart';
import 's4_recommendation_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final GlobalKey<ScaffoldState> _scaffoldKey = GlobalKey<ScaffoldState>();

  String _formatDate(DateTime date) {
    return DateFormat('EEEE, d MMMM y', 'id_ID').format(date);
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadDashboard();
    });
  }

  Future<void> _loadDashboard() async {
    if (!mounted) return;
    final auth = Provider.of<AuthProvider>(context, listen: false);
    await Provider.of<DashboardProvider>(context, listen: false)
        .fetchDashboardData(auth);
  }

  Future<void> _openRecommendation(Map<String, dynamic>? todayMenu) async {
    final hasTodayMenu = todayMenu != null;
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => RecommendationScreen(
          recId: hasTodayMenu ? todayMenu['rec_id'] as int? : null,
          autoGenerate: !hasTodayMenu,
        ),
      ),
    );
    if (!mounted) return;
    await _loadDashboard();
  }

  @override
  Widget build(BuildContext context) {
    final dashProv = Provider.of<DashboardProvider>(context);

    return Scaffold(
      key: _scaffoldKey,
      backgroundColor: AppColors.background,
      drawer: const MainDrawer(activeRoute: 'dashboard'),
      appBar: AppBar(
        title: const Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.health_and_safety_rounded,
              color: AppColors.primaryDark,
              size: 22,
            ),
            SizedBox(width: 8),
            Text(
              'GlucoMenu',
              style: TextStyle(
                color: AppColors.primaryDark,
                fontWeight: FontWeight.w800,
              ),
            ),
          ],
        ),
        leading: IconButton(
          tooltip: 'Buka menu navigasi',
          icon: const Icon(Icons.menu_rounded),
          onPressed: () => _scaffoldKey.currentState?.openDrawer(),
        ),
      ),
      body: dashProv.isLoading
          ? const Center(
              child: CircularProgressIndicator(
                color: AppColors.primaryDark,
                semanticsLabel: 'Memuat ringkasan gizi harian',
              ),
            )
          : dashProv.errorMessage != null || dashProv.nutritionNeeds == null
              ? ErrorStateView(
                  message: dashProv.errorMessage ?? 'Gagal memuat data beranda.',
                  onRetry: _loadDashboard,
                )
              : RefreshIndicator(
                  color: AppColors.primaryDark,
                  onRefresh: _loadDashboard,
                  child: _buildContent(context, dashProv),
                ),
    );
  }

  Widget _buildContent(BuildContext context, DashboardProvider dashProv) {
    final needs = dashProv.nutritionNeeds!;
    final todayMenu = dashProv.todayMenu;

    final targetKalori = (needs['energi_harian'] as num).toDouble();
    final terpakai = todayMenu != null
        ? ((todayMenu['total_energi'] ?? 0.0) as num).toDouble()
        : 0.0;
    final tersisa = (targetKalori - terpakai).clamp(0.0, targetKalori);
    final progress =
        targetKalori > 0 ? (terpakai / targetKalori).clamp(0.0, 1.0) : 0.0;

    return SingleChildScrollView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
      child: ResponsiveBody(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Sapaan & Tanggal
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Halo, ${dashProv.userName}',
                        style: const TextStyle(
                          fontSize: 22,
                          fontWeight: FontWeight.w800,
                          color: AppColors.textPrimary,
                          letterSpacing: -0.4,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const SizedBox(height: 4),
                      Row(
                        children: [
                          const Icon(
                            Icons.calendar_today_outlined,
                            size: 14,
                            color: AppColors.textMuted,
                          ),
                          const SizedBox(width: 6),
                          Flexible(
                            child: Text(
                              _formatDate(dashProv.serverTime),
                              style: const TextStyle(
                                fontSize: 13.5,
                                color: AppColors.textSecondary,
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
            const SizedBox(height: 20),

            // Card Kalori Utama
            AppCard(
              padding: const EdgeInsets.all(22),
              radius: 22,
              child: Column(
                children: [
                  Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'Target Kalori Harian',
                          style: TextStyle(
                            fontSize: 16.5,
                            fontWeight: FontWeight.w700,
                            color: AppColors.textPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Flexible(
                        child: StatusPill(
                          label: todayMenu != null ? 'Menu Aktif' : 'Belum Dibuat',
                          fg: todayMenu != null
                              ? AppColors.primaryDark
                              : AppColors.textSecondary,
                          bg: todayMenu != null
                              ? AppColors.primarySoft
                              : AppColors.surfaceMuted,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 24),
                  CalorieRing(
                    progress: progress,
                    remaining: tersisa,
                    consumed: terpakai,
                    target: targetKalori,
                  ),
                  const SizedBox(height: 24),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 14,
                    ),
                    decoration: BoxDecoration(
                      color: AppColors.surfaceMuted,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: Row(
                      children: [
                        Expanded(
                          child: _CalorieStatColumn(
                            label: 'Rencana Menu',
                            value: '${terpakai.toStringAsFixed(0)} kkal',
                            dotColor: AppColors.primary,
                          ),
                        ),
                        Container(
                          width: 1,
                          height: 32,
                          color: AppColors.border,
                        ),
                        Expanded(
                          child: _CalorieStatColumn(
                            label: 'Target Harian',
                            value: '${targetKalori.toStringAsFixed(0)} kkal',
                            dotColor: AppColors.calorieFg,
                            alignEnd: true,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 18),

            // 4 Kartu Makro
            Row(
              children: [
                Expanded(
                  child: _MacroCard(
                    title: 'Karbohidrat',
                    target: (needs['target_karbohidrat'] as num).toDouble(),
                    consumed: todayMenu != null
                        ? ((todayMenu['total_karbohidrat'] ?? 0.0) as num)
                            .toDouble()
                        : 0.0,
                    icon: Icons.grain_rounded,
                    color: AppColors.carb,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _MacroCard(
                    title: 'Protein',
                    target: (needs['target_protein'] as num).toDouble(),
                    consumed: todayMenu != null
                        ? ((todayMenu['total_protein'] ?? 0.0) as num).toDouble()
                        : 0.0,
                    icon: Icons.egg_alt_outlined,
                    color: AppColors.protein,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: _MacroCard(
                    title: 'Lemak',
                    target: (needs['target_lemak'] as num).toDouble(),
                    consumed: todayMenu != null
                        ? ((todayMenu['total_lemak'] ?? 0.0) as num).toDouble()
                        : 0.0,
                    icon: Icons.water_drop_outlined,
                    color: AppColors.fat,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _MacroCard(
                    title: 'Serat',
                    target: (needs['target_serat'] as num).toDouble(),
                    consumed: todayMenu != null
                        ? ((todayMenu['total_serat'] ?? 0.0) as num).toDouble()
                        : 0.0,
                    icon: Icons.eco_outlined,
                    color: AppColors.fiber,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 26),

            // Header 5 Slot Rencana Menu (OQ-1: 5 slot terpisah)
            Row(
              children: [
                const Expanded(
                  child: Text(
                    'Rencana 5 Waktu Makan',
                    style: TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w800,
                      color: AppColors.textPrimary,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                Text(
                  todayMenu != null ? '5/5 slot siap' : '0/5 slot',
                  style: const TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: AppColors.textSecondary,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),

            _buildSlotList(todayMenu),

            const SizedBox(height: 24),

            // CTA Utama
            ElevatedButton.icon(
              onPressed: () => _openRecommendation(todayMenu),
              icon: Icon(
                todayMenu != null
                    ? Icons.restaurant_menu_rounded
                    : Icons.auto_awesome_rounded,
              ),
              label: Text(
                todayMenu != null
                    ? 'Lihat Rekomendasi Hari Ini'
                    : 'Buat Rekomendasi Hari Ini',
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSlotList(Map<String, dynamic>? todayMenu) {
    final summaries = (todayMenu?['slot_summary'] as List?) ?? [];

    return Column(
      children: AppFormatters.slotOrder.map((slotKey) {
        Map<String, dynamic>? matched;
        for (final item in summaries) {
          if (item is Map<String, dynamic> && item['slot_name'] == slotKey) {
            matched = item;
            break;
          }
        }
        final hasData = matched != null;
        final label = AppFormatters.slotLabel(slotKey);
        final share = AppFormatters.slotEnergyShare(slotKey);
        final icon = AppFormatters.slotIcon(slotKey);
        final slotEnergi = matched?['slot_energi'];

        return Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Semantics(
            button: true,
            label:
                '$label, ${hasData ? 'menu sudah disiapkan' : 'belum ada menu'}, $share',
            child: Material(
              color: AppColors.surface,
              borderRadius: BorderRadius.circular(16),
              clipBehavior: Clip.antiAlias,
              child: InkWell(
                onTap: () => _openRecommendation(todayMenu),
                borderRadius: BorderRadius.circular(16),
                child: ExcludeSemantics(
                  child: Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 13,
                ),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: hasData ? AppColors.primaryBorder : AppColors.border,
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      width: 44,
                      height: 44,
                      decoration: BoxDecoration(
                        color: hasData
                            ? AppColors.primarySoft
                            : AppColors.surfaceMuted,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(
                        icon,
                        color: hasData
                            ? AppColors.primaryDark
                            : AppColors.textMuted,
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            label,
                            style: const TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.w700,
                              color: AppColors.textPrimary,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            hasData
                                ? (slotEnergi != null
                                    ? '${(slotEnergi as num).toStringAsFixed(0)} kkal • $share'
                                    : 'Sudah disiapkan • $share')
                                : 'Belum ada menu • $share',
                            style: TextStyle(
                              fontSize: 12.5,
                              color: hasData
                                  ? AppColors.primaryDark
                                  : AppColors.textMuted,
                              fontWeight:
                                  hasData ? FontWeight.w600 : FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Icon(
                      hasData
                          ? Icons.check_circle_rounded
                          : Icons.chevron_right_rounded,
                      color: hasData
                          ? AppColors.primary
                          : AppColors.textMuted,
                      size: 22,
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
      }).toList(),
    );
  }
}

class _CalorieStatColumn extends StatelessWidget {
  final String label;
  final String value;
  final Color dotColor;
  final bool alignEnd;

  const _CalorieStatColumn({
    required this.label,
    required this.value,
    required this.dotColor,
    this.alignEnd = false,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment:
          alignEnd ? CrossAxisAlignment.end : CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(
                color: dotColor,
                shape: BoxShape.circle,
              ),
            ),
            const SizedBox(width: 6),
            Flexible(
              child: Text(
                label,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 12,
                  color: AppColors.textSecondary,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: const TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w800,
            color: AppColors.textPrimary,
            fontFeatures: [FontFeature.tabularFigures()],
          ),
        ),
      ],
    );
  }
}

class _MacroCard extends StatelessWidget {
  final String title;
  final double target;
  final double consumed;
  final IconData icon;
  final Color color;

  const _MacroCard({
    required this.title,
    required this.target,
    required this.consumed,
    required this.icon,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    final progress = target > 0 ? (consumed / target).clamp(0.0, 1.0) : 0.0;

    return Semantics(
      container: true,
      excludeSemantics: true,
      label:
          '$title ${consumed.toStringAsFixed(0)} gram dari target ${target.toStringAsFixed(0)} gram',
      child: AppCard(
        padding: const EdgeInsets.all(16),
        radius: 16,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(6),
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Icon(icon, size: 16, color: color),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    title,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w700,
                      color: AppColors.textSecondary,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            FittedBox(
              fit: BoxFit.scaleDown,
              alignment: Alignment.centerLeft,
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.baseline,
                textBaseline: TextBaseline.alphabetic,
                children: [
                  Text(
                    consumed.toStringAsFixed(0),
                    style: const TextStyle(
                      fontSize: 24,
                      fontWeight: FontWeight.w800,
                      color: AppColors.textPrimary,
                      fontFeatures: [FontFeature.tabularFigures()],
                    ),
                  ),
                  const SizedBox(width: 3),
                  Text(
                    '/ ${target.toStringAsFixed(0)} g',
                    style: const TextStyle(
                      fontSize: 12.5,
                      fontWeight: FontWeight.w600,
                      color: AppColors.textMuted,
                      fontFeatures: [FontFeature.tabularFigures()],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
            ClipRRect(
              borderRadius: BorderRadius.circular(999),
              child: LinearProgressIndicator(
                value: progress,
                backgroundColor: color.withValues(alpha: 0.14),
                color: color,
                minHeight: 6,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
