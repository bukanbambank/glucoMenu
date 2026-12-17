import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/api_client.dart';
import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/dashboard_provider.dart';
import '../providers/history_provider.dart';
import '../providers/profile_provider.dart';
import '../providers/recommendation_provider.dart';
import '../screens/s4_recommendation_screen.dart';
import '../screens/s6_imt_calculator_screen.dart';
import '../screens/s7_history_screen.dart';
import '../screens/s8_profile_screen.dart';
import 'app_components.dart';

class MainDrawer extends StatefulWidget {
  final String activeRoute;

  const MainDrawer({super.key, required this.activeRoute});

  @override
  State<MainDrawer> createState() => _MainDrawerState();
}

class _MainDrawerState extends State<MainDrawer> {
  String _nama = 'Pengguna';
  String _imtLabel = 'IMT: -';
  String? _klasifikasiImt;

  @override
  void initState() {
    super.initState();
    _seedFromProviders();
    _fetchProfileData();
  }

  void _seedFromProviders() {
    final prof = Provider.of<ProfileProvider>(context, listen: false).profileData;
    final dashName = Provider.of<DashboardProvider>(context, listen: false).userName;
    if (prof != null) {
      _applyProfileData(prof);
    } else if (dashName.isNotEmpty && dashName != 'Pengguna') {
      _nama = dashName;
    }
  }

  void _applyProfileData(Map<String, dynamic> data) {
    _nama = (data['nama_pengguna'] ?? _nama).toString();
    final imt = data['imt'];
    _klasifikasiImt = data['klasifikasi_imt']?.toString();
    if (imt != null) {
      _imtLabel = 'IMT ${(imt as num).toStringAsFixed(1)}';
    } else {
      _imtLabel = 'IMT: -';
    }
  }

  Future<void> _fetchProfileData() async {
    try {
      final response = await ApiClient.get('/profile');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        if (mounted) {
          setState(() => _applyProfileData(data));
        }
      }
    } catch (_) {
      // Gunakan data lokal dari provider jika jaringan sedang offline
    }
  }

  Future<void> _confirmLogout() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Keluar dari Akun'),
        content: const Text('Apakah Anda yakin ingin keluar dari GlucoMenu?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Batal'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: TextButton.styleFrom(foregroundColor: AppColors.error),
            child: const Text('Keluar'),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      Navigator.of(context).popUntil((route) => route.isFirst);
      Provider.of<RecommendationProvider>(context, listen: false).clear();
      Provider.of<DashboardProvider>(context, listen: false).clear();
      Provider.of<ProfileProvider>(context, listen: false).clear();
      Provider.of<HistoryProvider>(context, listen: false).clear();
      Provider.of<AuthProvider>(context, listen: false).logout();
    }
  }

  @override
  Widget build(BuildContext context) {
    final imtStyle = AppFormatters.imtColors(_klasifikasiImt);

    return Drawer(
      backgroundColor: AppColors.surface,
      child: Column(
        children: [
          // Header Profil dengan Gradasi Lembut
          Container(
            width: double.infinity,
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [AppColors.primaryDark, AppColors.primaryDeep],
              ),
            ),
            padding: EdgeInsets.only(
              top: MediaQuery.paddingOf(context).top + 20,
              left: 20,
              right: 20,
              bottom: 20,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    ExcludeSemantics(
                      child: CircleAvatar(
                        radius: 28,
                        backgroundColor: Colors.black.withValues(alpha: 0.2),
                        child: Text(
                          AppFormatters.initials(_nama),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 20,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            _nama,
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 17,
                              fontWeight: FontWeight.w700,
                            ),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                          ),
                          const SizedBox(height: 2),
                          const Text(
                            'Diabetes Melitus Tipe 2',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 12.5,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                StatusPill(
                  label: _klasifikasiImt != null && _klasifikasiImt!.isNotEmpty
                      ? '$_imtLabel • $_klasifikasiImt'
                      : _imtLabel,
                  fg: imtStyle.fg,
                  bg: imtStyle.bg,
                  icon: Icons.monitor_weight_outlined,
                ),
              ],
            ),
          ),

          // Menu Navigasi
          Expanded(
            child: ListView(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
              children: [
                _buildMenuItem(
                  context: context,
                  icon: Icons.dashboard_outlined,
                  activeIcon: Icons.dashboard_rounded,
                  title: 'Beranda',
                  route: 'dashboard',
                  isActive: widget.activeRoute == 'dashboard',
                ),
                _buildMenuItem(
                  context: context,
                  icon: Icons.auto_awesome_outlined,
                  activeIcon: Icons.auto_awesome_rounded,
                  title: 'Rekomendasi Hari Ini',
                  route: 'rekomendasi',
                  isActive: widget.activeRoute == 'rekomendasi',
                ),
                _buildMenuItem(
                  context: context,
                  icon: Icons.history_rounded,
                  activeIcon: Icons.history_rounded,
                  title: 'Riwayat Rekomendasi',
                  route: 'riwayat',
                  isActive: widget.activeRoute == 'riwayat',
                ),
                _buildMenuItem(
                  context: context,
                  icon: Icons.calculate_outlined,
                  activeIcon: Icons.calculate_rounded,
                  title: 'Kalkulator IMT',
                  route: 'kalkulator',
                  isActive: widget.activeRoute == 'kalkulator',
                ),
                _buildMenuItem(
                  context: context,
                  icon: Icons.person_outline_rounded,
                  activeIcon: Icons.person_rounded,
                  title: 'Profil Saya',
                  route: 'profil',
                  isActive: widget.activeRoute == 'profil',
                ),
              ],
            ),
          ),

          // Footer Disclaimer FR-17 & Keluar
          SafeArea(
            top: false,
            child: Container(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
              decoration: const BoxDecoration(
                border: Border(top: BorderSide(color: AppColors.border)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const DisclaimerBanner(compact: true),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: _confirmLogout,
                    icon: const Icon(Icons.logout_rounded, size: 18),
                    label: const Text('Keluar'),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.error,
                      side: const BorderSide(color: AppColors.errorBorder),
                      backgroundColor: AppColors.errorBg,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMenuItem({
    required BuildContext context,
    required IconData icon,
    required IconData activeIcon,
    required String title,
    required String route,
    required bool isActive,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Semantics(
        selected: isActive,
        child: ListTile(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          leading: Icon(
            isActive ? activeIcon : icon,
            color: isActive ? AppColors.primaryDark : AppColors.textSecondary,
          ),
          title: Text(
            title,
            style: TextStyle(
              color: isActive ? AppColors.primaryDark : AppColors.textPrimary,
              fontWeight: isActive ? FontWeight.w700 : FontWeight.w500,
              fontSize: 14.5,
            ),
          ),
          selected: isActive,
          selectedTileColor: AppColors.primarySoft,
          onTap: () {
            if (isActive) {
              Navigator.pop(context);
              return;
            }
            Navigator.pop(context);

            if (route == 'dashboard') {
              Navigator.of(context).popUntil((r) => r.isFirst);
              return;
            }

            final Widget targetScreen;
            if (route == 'rekomendasi') {
              final dashboardProv =
                  Provider.of<DashboardProvider>(context, listen: false);
              final todayMenu = dashboardProv.todayMenu;
              targetScreen = RecommendationScreen(
                recId: todayMenu != null ? todayMenu['rec_id'] as int? : null,
                autoGenerate: false,
              );
            } else if (route == 'kalkulator') {
              targetScreen = const ImtCalculatorScreen();
            } else if (route == 'riwayat') {
              targetScreen = const HistoryScreen();
            } else if (route == 'profil') {
              targetScreen = const MyProfileScreen();
            } else {
              return;
            }

            if (widget.activeRoute == 'dashboard') {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (context) => targetScreen),
              );
            } else {
              Navigator.pushReplacement(
                context,
                MaterialPageRoute(builder: (context) => targetScreen),
              );
            }
          },
        ),
      ),
    );
  }
}
