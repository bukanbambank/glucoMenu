import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../core/app_theme.dart';
import '../providers/history_provider.dart';
import '../providers/recommendation_provider.dart';
import '../widgets/app_components.dart';
import '../widgets/main_drawer.dart';
import 's4_recommendation_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      Provider.of<HistoryProvider>(context, listen: false)
          .fetchHistory(isRefresh: true);
    });
  }

  String _formatDate(String isoString) {
    try {
      final date = DateTime.parse(isoString);
      return DateFormat('EEEE, dd MMM yyyy', 'id_ID').format(date);
    } catch (_) {
      return isoString.split('T').first;
    }
  }

  @override
  Widget build(BuildContext context) {
    final histProv = Provider.of<HistoryProvider>(context);

    return Scaffold(
      backgroundColor: AppColors.background,
      drawer: const MainDrawer(activeRoute: 'riwayat'),
      appBar: AppBar(
        title: const Text('Riwayat Rekomendasi'),
        leading: Builder(
          builder: (ctx) => IconButton(
            tooltip: 'Buka menu navigasi',
            icon: const Icon(Icons.menu_rounded),
            onPressed: () => Scaffold.of(ctx).openDrawer(),
          ),
        ),
      ),
      body: RefreshIndicator(
        onRefresh: () => histProv.fetchHistory(isRefresh: true),
        color: AppColors.primaryDark,
        child: histProv.isLoading
            ? const Center(
                child: CircularProgressIndicator(
                  color: AppColors.primaryDark,
                  semanticsLabel: 'Memuat riwayat rekomendasi',
                ),
              )
            : histProv.errorMessage != null && histProv.items.isEmpty
                ? ErrorStateView(
                    message: histProv.errorMessage!,
                    onRetry: () => histProv.fetchHistory(isRefresh: true),
                  )
                : histProv.items.isEmpty
                    ? _buildEmptyState()
                    : _buildList(histProv),
      ),
    );
  }

  Widget _buildEmptyState() {
    return LayoutBuilder(
      builder: (context, constraints) {
        return SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: const Center(
              child: ResponsiveBody(
                maxWidth: 420,
                child: EmptyStateView(
                  icon: Icons.history_rounded,
                  title: 'Belum Ada Riwayat Tersimpan',
                  subtitle:
                      'Rekomendasi menu harian yang Anda simpan akan muncul di sini agar mudah dibuka kembali.',
                ),
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _buildList(HistoryProvider histProv) {
    return ResponsiveBody(
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        itemCount: histProv.items.length + 1,
        itemBuilder: (context, index) {
          if (index == histProv.items.length) {
            if (histProv.hasMore) {
              return _buildLoadMoreButton(histProv);
            }
            return const Padding(
              padding: EdgeInsets.symmetric(vertical: 20),
              child: Center(
                child: Text(
                  'Semua riwayat telah dimuat',
                  style: TextStyle(color: AppColors.textMuted, fontSize: 12.5),
                ),
              ),
            );
          }

          final item = histProv.items[index] as Map<String, dynamic>;
          return _buildHistoryCard(item);
        },
      ),
    );
  }

  Widget _buildHistoryCard(Map<String, dynamic> item) {
    final summaries = (item['slot_summary'] as List?) ?? [];
    final dateRaw = (item['saved_at'] ?? item['created_at'] ?? '').toString();
    final dateDisplay = _formatDate(dateRaw);
    final totalKkal = ((item['total_energi'] ?? 0) as num).toDouble();
    final recId = item['rec_id'] as int;

    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: AppCard(
        padding: const EdgeInsets.all(18),
        radius: 18,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Container(
                  width: 40,
                  height: 40,
                  decoration: BoxDecoration(
                    color: AppColors.primarySoft,
                    borderRadius: BorderRadius.circular(11),
                  ),
                  child: const Icon(
                    Icons.calendar_today_rounded,
                    size: 18,
                    color: AppColors.primaryDark,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        dateDisplay,
                        style: const TextStyle(
                          fontWeight: FontWeight.w700,
                          fontSize: 15,
                          color: AppColors.textPrimary,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${summaries.length} waktu makan tersimpan',
                        style: const TextStyle(
                          fontSize: 12.5,
                          color: AppColors.textMuted,
                        ),
                      ),
                    ],
                  ),
                ),
                StatusPill(
                  label: '${totalKkal.toStringAsFixed(0)} kkal',
                  fg: AppColors.calorieFg,
                  bg: AppColors.calorieBg,
                  border: AppColors.calorieBorder,
                ),
              ],
            ),
            const SizedBox(height: 14),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: summaries.map((s) {
                final slotKey = (s['slot_name'] ?? '').toString();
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
                    AppFormatters.slotLabel(slotKey),
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: AppColors.textSecondary,
                    ),
                  ),
                );
              }).toList(),
            ),
            const SizedBox(height: 16),
            Semantics(
              label: 'Lihat detail menu tanggal $dateDisplay',
              button: true,
              child: OutlinedButton.icon(
                onPressed: () => _openDetail(recId),
                icon: const Icon(Icons.visibility_outlined, size: 18),
                label: const Text('Lihat Detail Menu'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildLoadMoreButton(HistoryProvider histProv) {
    if (histProv.isLoadingMore) {
      return const Padding(
        padding: EdgeInsets.all(16),
        child: Center(
          child: CircularProgressIndicator(
            color: AppColors.primaryDark,
            semanticsLabel: 'Memuat riwayat tambahan',
          ),
        ),
      );
    }

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Center(
        child: OutlinedButton(
          onPressed: () => histProv.fetchHistory(),
          child: const Text('Muat Lebih Banyak'),
        ),
      ),
    );
  }

  Future<void> _openDetail(int recId) async {
    showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (_) => const Center(
        child: CircularProgressIndicator(
          color: AppColors.primaryDark,
          semanticsLabel: 'Memuat detail rekomendasi',
        ),
      ),
    );

    final recProv = Provider.of<RecommendationProvider>(context, listen: false);
    final success = await recProv.loadExistingRecommendation(recId);

    if (!mounted) return;
    Navigator.pop(context);

    if (success) {
      await Navigator.push(
        context,
        MaterialPageRoute(builder: (context) => const RecommendationScreen()),
      );
      if (!mounted) return;
      Provider.of<HistoryProvider>(context, listen: false)
          .fetchHistory(isRefresh: true);
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Gagal memuat detail riwayat'),
          backgroundColor: AppColors.error,
        ),
      );
    }
  }
}
