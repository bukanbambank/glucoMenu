import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/dashboard_provider.dart';
import '../providers/profile_provider.dart';
import '../widgets/app_components.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final _formKey = GlobalKey<FormState>();

  final _usiaController = TextEditingController();
  final _beratBadanController = TextEditingController();
  final _tinggiBadanController = TextEditingController();

  String? _jenisKelamin; // 'L' atau 'P'
  String? _tingkatAktivitas; // 'ringan', 'sedang', 'berat'
  bool _showValidationError = false;

  @override
  void initState() {
    super.initState();
    // Pre-fill data jika layar dibuka dari "Edit Profil" (S8)
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final existing = Provider.of<ProfileProvider>(context, listen: false).profileData;
      if (existing != null) {
        setState(() {
          if (existing['usia'] != null) {
            _usiaController.text = existing['usia'].toString();
          }
          if (existing['berat_badan'] != null) {
            _beratBadanController.text = existing['berat_badan'].toString();
          }
          if (existing['tinggi_badan'] != null) {
            _tinggiBadanController.text = existing['tinggi_badan'].toString();
          }
          if (existing['jenis_kelamin'] != null) {
            _jenisKelamin = existing['jenis_kelamin'].toString();
          }
          if (existing['tingkat_aktivitas'] != null) {
            _tingkatAktivitas = existing['tingkat_aktivitas'].toString().toLowerCase();
          }
        });
      }
    });
  }

  @override
  void dispose() {
    _usiaController.dispose();
    _beratBadanController.dispose();
    _tinggiBadanController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final formValid = _formKey.currentState!.validate();
    final selectionsValid = _jenisKelamin != null && _tingkatAktivitas != null;
    setState(() => _showValidationError = !selectionsValid);

    if (!formValid || !selectionsValid) return;

    final profileProv = Provider.of<ProfileProvider>(context, listen: false);
    final authProv = Provider.of<AuthProvider>(context, listen: false);
    final dashboardProv = Provider.of<DashboardProvider>(context, listen: false);

    final success = await profileProv.saveProfile(
      usia: int.parse(_usiaController.text.trim()),
      jenisKelamin: _jenisKelamin!,
      beratBadan: double.parse(_beratBadanController.text.trim().replaceAll(',', '.')),
      tinggiBadan: double.parse(_tinggiBadanController.text.trim().replaceAll(',', '.')),
      tingkatAktivitas: _tingkatAktivitas!,
      authProvider: authProv,
    );

    if (success && mounted) {
      dashboardProv.fetchDashboardData(authProv);
      profileProv.fetchProfile();

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Profil kesehatan berhasil disimpan'),
          backgroundColor: AppColors.primaryDark,
        ),
      );

      if (Navigator.canPop(context)) {
        Navigator.pop(context);
      }
    } else if (!success && mounted && profileProv.errorMessage != null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(profileProv.errorMessage!),
          backgroundColor: AppColors.error,
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final profileProv = Provider.of<ProfileProvider>(context);
    final isEditing = Navigator.canPop(context);

    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: isEditing
          ? AppBar(
              title: const Text('Edit Profil Kesehatan'),
              leading: const BackButton(),
            )
          : null,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 24),
          child: ResponsiveBody(
            child: Form(
              key: _formKey,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (!isEditing) ...[
                    const Center(child: AppBrandMark(size: 56)),
                    const SizedBox(height: 16),
                    const Text(
                      'Lengkapi Profil Kesehatan',
                      style: TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.w800,
                        color: AppColors.textPrimary,
                        letterSpacing: -0.4,
                      ),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Data ini digunakan untuk menghitung kebutuhan kalori dan zat gizi harian sesuai pedoman Kemenkes RI.',
                      style: TextStyle(
                        fontSize: 14,
                        color: AppColors.textSecondary,
                        height: 1.5,
                      ),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 24),
                  ],

                  // Section 1: Data Pribadi
                  _SectionCard(
                    stepNumber: '1',
                    title: 'Data Pribadi',
                    subtitle: 'Usia dan jenis kelamin memengaruhi kebutuhan energi basal.',
                    children: [
                      _buildLabel('Usia (Tahun)'),
                      Semantics(
                        label: 'Usia dalam tahun',
                        child: TextFormField(
                          controller: _usiaController,
                          keyboardType: TextInputType.number,
                          textInputAction: TextInputAction.next,
                          decoration: const InputDecoration(
                            hintText: 'Contoh: 48',
                            suffixText: 'tahun',
                            prefixIcon: Icon(Icons.cake_outlined),
                          ),
                          validator: (v) {
                            if (v == null || v.trim().isEmpty) return 'Usia wajib diisi';
                            final val = int.tryParse(v.trim());
                            if (val == null || val < 18 || val > 100) {
                              return 'Masukkan usia dewasa (18–100 tahun)';
                            }
                            return null;
                          },
                        ),
                      ),
                      const SizedBox(height: 18),
                      _buildLabel('Jenis Kelamin'),
                      Row(
                        children: [
                          Expanded(
                            child: _SelectableOptionTile(
                              label: 'Laki-laki',
                              icon: Icons.male_rounded,
                              selected: _jenisKelamin == 'L',
                              onTap: () => setState(() => _jenisKelamin = 'L'),
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: _SelectableOptionTile(
                              label: 'Perempuan',
                              icon: Icons.female_rounded,
                              selected: _jenisKelamin == 'P',
                              onTap: () => setState(() => _jenisKelamin = 'P'),
                            ),
                          ),
                        ],
                      ),
                      if (_showValidationError && _jenisKelamin == null)
                        Semantics(
                          container: true,
                          liveRegion: true,
                          child: const Padding(
                            padding: EdgeInsets.only(top: 8),
                            child: Text(
                              'Silakan pilih jenis kelamin',
                              style: TextStyle(color: AppColors.error, fontSize: 12.5),
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 18),

                  // Section 2: Metrik Tubuh
                  _SectionCard(
                    stepNumber: '2',
                    title: 'Metrik Tubuh',
                    subtitle: 'Untuk menghitung IMT dan Berat Badan Ideal (BBI).',
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                _buildLabel('Berat Badan'),
                                Semantics(
                                  label: 'Berat Badan dalam kilogram',
                                  child: TextFormField(
                                    controller: _beratBadanController,
                                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                                    textInputAction: TextInputAction.next,
                                    decoration: const InputDecoration(
                                      hintText: '65',
                                      suffixText: 'kg',
                                    ),
                                    validator: (v) {
                                      if (v == null || v.trim().isEmpty) {
                                        return 'Wajib diisi';
                                      }
                                      final val = double.tryParse(v.trim().replaceAll(',', '.'));
                                      if (val == null || val < 30 || val > 200) {
                                        return '30–200 kg';
                                      }
                                      return null;
                                    },
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                _buildLabel('Tinggi Badan'),
                                Semantics(
                                  label: 'Tinggi Badan dalam sentimeter',
                                  child: TextFormField(
                                    controller: _tinggiBadanController,
                                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                                    textInputAction: TextInputAction.done,
                                    decoration: const InputDecoration(
                                      hintText: '165',
                                      suffixText: 'cm',
                                    ),
                                    validator: (v) {
                                      if (v == null || v.trim().isEmpty) {
                                        return 'Wajib diisi';
                                      }
                                      final val = double.tryParse(v.trim().replaceAll(',', '.'));
                                      if (val == null || val < 120 || val > 220) {
                                        return '120–220 cm';
                                      }
                                      return null;
                                    },
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                  const SizedBox(height: 18),

                  // Section 3: Tingkat Aktivitas
                  _SectionCard(
                    stepNumber: '3',
                    title: 'Tingkat Aktivitas Harian',
                    subtitle: 'Pilih aktivitas yang paling menggambarkan rutinitas Anda.',
                    children: [
                      _ActivityCardOption(
                        title: 'Ringan',
                        description:
                            'Pegawai kantor, guru, atau aktivitas rumah tangga ringan.',
                        icon: Icons.chair_alt_rounded,
                        selected: _tingkatAktivitas == 'ringan',
                        onTap: () => setState(() => _tingkatAktivitas = 'ringan'),
                      ),
                      const SizedBox(height: 10),
                      _ActivityCardOption(
                        title: 'Sedang',
                        description:
                            'Pekerja industri ringan, mahasiswa aktif, atau sering berjalan kaki.',
                        icon: Icons.directions_walk_rounded,
                        selected: _tingkatAktivitas == 'sedang',
                        onTap: () => setState(() => _tingkatAktivitas = 'sedang'),
                      ),
                      const SizedBox(height: 10),
                      _ActivityCardOption(
                        title: 'Berat',
                        description:
                            'Petani, buruh fisik, pekerja lapangan berat, atau atlet.',
                        icon: Icons.fitness_center_rounded,
                        selected: _tingkatAktivitas == 'berat',
                        onTap: () => setState(() => _tingkatAktivitas = 'berat'),
                      ),
                      if (_showValidationError && _tingkatAktivitas == null)
                        Semantics(
                          container: true,
                          liveRegion: true,
                          child: const Padding(
                            padding: EdgeInsets.only(top: 8),
                            child: Text(
                              'Silakan pilih tingkat aktivitas harian',
                              style: TextStyle(color: AppColors.error, fontSize: 12.5),
                            ),
                          ),
                        ),
                    ],
                  ),
                  const SizedBox(height: 24),

                  ElevatedButton(
                    onPressed: profileProv.isLoading ? null : _submit,
                    child: profileProv.isLoading
                        ? const SizedBox(
                            width: 22,
                            height: 22,
                            child: CircularProgressIndicator(
                              color: Colors.white,
                              strokeWidth: 2.4,
                              semanticsLabel: 'Menyimpan profil kesehatan',
                            ),
                          )
                        : Row(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Flexible(
                                child: Text(
                                  isEditing ? 'Simpan Perubahan' : 'Simpan Profil',
                                  textAlign: TextAlign.center,
                                ),
                              ),
                              const SizedBox(width: 8),
                              const Icon(Icons.check_circle_outline_rounded, size: 20),
                            ],
                          ),
                  ),
                  const SizedBox(height: 16),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildLabel(String text) {
    return ExcludeSemantics(
      child: Padding(
        padding: const EdgeInsets.only(bottom: 7),
        child: Text(
          text,
          style: const TextStyle(
            fontSize: 13.5,
            color: AppColors.textPrimary,
            fontWeight: FontWeight.w600,
          ),
        ),
      ),
    );
  }
}

class _SectionCard extends StatelessWidget {
  final String stepNumber;
  final String title;
  final String subtitle;
  final List<Widget> children;

  const _SectionCard({
    required this.stepNumber,
    required this.title,
    required this.subtitle,
    required this.children,
  });

  @override
  Widget build(BuildContext context) {
    return AppCard(
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              ConstrainedBox(
                constraints: const BoxConstraints(minWidth: 28, minHeight: 28),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: AppColors.primarySoft,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Text(
                    stepNumber,
                    style: const TextStyle(
                      color: AppColors.primaryDark,
                      fontWeight: FontWeight.w800,
                      fontSize: 13.5,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: AppColors.textPrimary,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            style: const TextStyle(
              fontSize: 13,
              color: AppColors.textSecondary,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 18),
          ...children,
        ],
      ),
    );
  }
}

class _SelectableOptionTile extends StatelessWidget {
  final String label;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;

  const _SelectableOptionTile({
    required this.label,
    required this.icon,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return MergeSemantics(
      child: Semantics(
        inMutuallyExclusiveGroup: true,
        checked: selected,
        child: Material(
          color: selected ? AppColors.primarySoft : AppColors.surfaceMuted,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
            side: BorderSide(
              color: selected ? AppColors.primaryDark : AppColors.inputBorder,
              width: selected ? 1.6 : 1,
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: onTap,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 48),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      icon,
                      size: 20,
                      color: selected ? AppColors.primaryDark : AppColors.textSecondary,
                    ),
                    const SizedBox(width: 6),
                    Flexible(
                      child: Text(
                        label,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: selected ? FontWeight.w700 : FontWeight.w600,
                          color: selected ? AppColors.primaryDark : AppColors.textPrimary,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ActivityCardOption extends StatelessWidget {
  final String title;
  final String description;
  final IconData icon;
  final bool selected;
  final VoidCallback onTap;

  const _ActivityCardOption({
    required this.title,
    required this.description,
    required this.icon,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return MergeSemantics(
      child: Semantics(
        inMutuallyExclusiveGroup: true,
        checked: selected,
        child: Material(
          color: selected ? AppColors.primarySoft : AppColors.surfaceMuted,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: BorderSide(
              color: selected ? AppColors.primaryDark : AppColors.inputBorder,
              width: selected ? 1.6 : 1,
            ),
          ),
          clipBehavior: Clip.antiAlias,
          child: InkWell(
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: selected ? AppColors.primaryDark : AppColors.surface,
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Icon(
                      icon,
                      size: 20,
                      color: selected ? Colors.white : AppColors.textSecondary,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          title,
                          style: TextStyle(
                            fontSize: 14.5,
                            fontWeight: FontWeight.w700,
                            color: selected ? AppColors.primaryDark : AppColors.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          description,
                          style: const TextStyle(
                            fontSize: 12.5,
                            color: AppColors.textSecondary,
                            height: 1.4,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  Icon(
                    selected
                        ? Icons.radio_button_checked_rounded
                        : Icons.radio_button_off_rounded,
                    color: selected ? AppColors.primaryDark : AppColors.textMuted,
                    size: 22,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
