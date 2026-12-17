import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/app_theme.dart';
import '../providers/profile_provider.dart';
import '../widgets/app_components.dart';
import '../widgets/main_drawer.dart';
import 's2_profile_screen.dart';

class MyProfileScreen extends StatefulWidget {
  const MyProfileScreen({super.key});

  @override
  State<MyProfileScreen> createState() => _MyProfileScreenState();
}

class _MyProfileScreenState extends State<MyProfileScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _refreshProfile();
    });
  }

  Future<void> _refreshProfile() async {
    if (!mounted) return;
    await Provider.of<ProfileProvider>(context, listen: false).fetchProfile();
  }

  Future<void> _openEditProfile() async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (context) => const ProfileScreen()),
    );
    if (!mounted) return;
    await _refreshProfile();
  }

  @override
  Widget build(BuildContext context) {
    final profProv = Provider.of<ProfileProvider>(context);

    return Scaffold(
      backgroundColor: AppColors.background,
      drawer: const MainDrawer(activeRoute: 'profil'),
      appBar: AppBar(
        title: const Text('Profil Saya'),
        leading: Builder(
          builder: (ctx) => IconButton(
            tooltip: 'Buka menu navigasi',
            icon: const Icon(Icons.menu_rounded),
            onPressed: () => Scaffold.of(ctx).openDrawer(),
          ),
        ),
      ),
      body: profProv.isLoading
          ? const Center(
              child: CircularProgressIndicator(
                color: AppColors.primaryDark,
                semanticsLabel: 'Memuat profil kesehatan',
              ),
            )
          : profProv.profileData == null
              ? ErrorStateView(
                  message: profProv.errorMessage ?? 'Gagal memuat profil Anda.',
                  onRetry: _refreshProfile,
                )
              : RefreshIndicator(
                  color: AppColors.primaryDark,
                  onRefresh: _refreshProfile,
                  child: _buildProfileContent(context, profProv.profileData!),
                ),
    );
  }

  Widget _buildProfileContent(BuildContext context, Map<String, dynamic> data) {
    final nama = (data['nama_pengguna'] ?? 'Pengguna').toString();
    final imtNum = data['imt'] as num?;
    final klasifikasi = data['klasifikasi_imt']?.toString();
    final imtStyle = AppFormatters.imtColors(klasifikasi);

    return SingleChildScrollView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
      child: ResponsiveBody(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Hero Header Profil
            AppCard(
              padding: const EdgeInsets.all(22),
              radius: 22,
              child: Column(
                children: [
                  ExcludeSemantics(
                    child: Container(
                      width: 82,
                      height: 82,
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                          colors: [AppColors.primaryDark, AppColors.primaryDeep],
                        ),
                        shape: BoxShape.circle,
                        boxShadow: [
                          BoxShadow(
                            color: AppColors.primaryDark.withValues(alpha: 0.25),
                            blurRadius: 14,
                            offset: const Offset(0, 5),
                          ),
                        ],
                      ),
                      alignment: Alignment.center,
                      child: Text(
                        AppFormatters.initials(nama),
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 30,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),
                  Text(
                    nama,
                    style: const TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w800,
                      color: AppColors.textPrimary,
                      letterSpacing: -0.3,
                    ),
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 6),
                  const StatusPill(
                    label: 'Diabetes Melitus Tipe 2',
                    fg: AppColors.primaryDark,
                    bg: AppColors.primarySoft,
                    border: AppColors.primaryBorder,
                    icon: Icons.medical_information_outlined,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // Disclaimer Edukatif Wajib FR-17
            const DisclaimerBanner(),
            const SizedBox(height: 16),

            // Ringkasan IMT + Skala Visual
            if (imtNum != null) ...[
              AppCard(
                padding: const EdgeInsets.all(20),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Expanded(
                          child: Text(
                            'Status IMT Saat Ini',
                            style: TextStyle(
                              fontSize: 15.5,
                              fontWeight: FontWeight.w700,
                              color: AppColors.textPrimary,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Flexible(
                          child: StatusPill(
                            label: klasifikasi ?? '-',
                            fg: imtStyle.fg,
                            bg: imtStyle.bg,
                            border: imtStyle.border,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.baseline,
                      textBaseline: TextBaseline.alphabetic,
                      children: [
                        Text(
                          imtNum.toDouble().toStringAsFixed(1),
                          style: const TextStyle(
                            fontSize: 36,
                            fontWeight: FontWeight.w800,
                            color: AppColors.primaryDark,
                            fontFeatures: [FontFeature.tabularFigures()],
                          ),
                        ),
                        const SizedBox(width: 6),
                        const Text(
                          'kg/m²',
                          style: TextStyle(
                            fontSize: 14,
                            color: AppColors.textMuted,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    ImtScaleBar(imt: imtNum.toDouble()),
                  ],
                ),
              ),
              const SizedBox(height: 16),
            ],

            // Kartu Data Biometrik & Aktivitas
            AppCard(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Data Biometrik & Aktivitas',
                    style: TextStyle(
                      fontSize: 15.5,
                      fontWeight: FontWeight.w700,
                      color: AppColors.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 12),
                  const Divider(height: 1),
                  _buildInfoRow(
                    Icons.cake_outlined,
                    'Usia',
                    '${data['usia'] ?? '-'} Tahun',
                  ),
                  const Divider(height: 1),
                  _buildInfoRow(
                    data['jenis_kelamin'] == 'L'
                        ? Icons.male_rounded
                        : Icons.female_rounded,
                    'Jenis Kelamin',
                    data['jenis_kelamin'] == 'L' ? 'Laki-laki' : 'Perempuan',
                  ),
                  const Divider(height: 1),
                  _buildInfoRow(
                    Icons.height_rounded,
                    'Tinggi Badan',
                    '${data['tinggi_badan'] ?? '-'} cm',
                  ),
                  const Divider(height: 1),
                  _buildInfoRow(
                    Icons.monitor_weight_outlined,
                    'Berat Badan',
                    '${data['berat_badan'] ?? '-'} kg',
                  ),
                  const Divider(height: 1),
                  _buildInfoRow(
                    Icons.directions_walk_rounded,
                    'Aktivitas Harian',
                    AppFormatters.activityLabel(data['tingkat_aktivitas']?.toString()),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),

            ElevatedButton.icon(
              onPressed: _openEditProfile,
              icon: const Icon(Icons.edit_outlined, size: 20),
              label: const Text('Edit Profil Kesehatan'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildInfoRow(IconData icon, String label, String value) {
    return MergeSemantics(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 12),
        child: Row(
          children: [
            Icon(icon, size: 19, color: AppColors.textMuted),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                label,
                style: const TextStyle(
                  color: AppColors.textSecondary,
                  fontSize: 14,
                ),
              ),
            ),
            Text(
              value,
              style: const TextStyle(
                fontWeight: FontWeight.w700,
                color: AppColors.textPrimary,
                fontSize: 14.5,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
