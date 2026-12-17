import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../core/api_client.dart';
import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/dashboard_provider.dart';
import '../providers/profile_provider.dart';
import '../widgets/app_components.dart';
import '../widgets/main_drawer.dart';

class ImtCalculatorScreen extends StatefulWidget {
  const ImtCalculatorScreen({super.key});

  @override
  State<ImtCalculatorScreen> createState() => _ImtCalculatorScreenState();
}

class _ImtCalculatorScreenState extends State<ImtCalculatorScreen> {
  final _formKey = GlobalKey<FormState>();
  final _bbController = TextEditingController();
  final _tbController = TextEditingController();

  bool _isLoading = false;
  Map<String, dynamic>? _result;

  @override
  void dispose() {
    _bbController.dispose();
    _tbController.dispose();
    super.dispose();
  }

  Future<void> _calculate({bool save = false}) async {
    if (!_formKey.currentState!.validate()) return;

    FocusScope.of(context).unfocus();
    setState(() => _isLoading = true);

    final body = {
      'berat_badan': double.parse(_bbController.text.trim().replaceAll(',', '.')),
      'tinggi_badan': double.parse(_tbController.text.trim().replaceAll(',', '.')),
      'save_to_profile': save,
    };

    try {
      final response = await ApiClient.post('/bmi/calculate', body: body);
      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        if (!mounted) return;
        setState(() => _result = decoded);

        if (save) {
          final auth = Provider.of<AuthProvider>(context, listen: false);
          Provider.of<ProfileProvider>(context, listen: false).fetchProfile();
          Provider.of<DashboardProvider>(context, listen: false)
              .fetchDashboardData(auth);
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Berat & tinggi badan berhasil disimpan ke profil!'),
              backgroundColor: AppColors.primaryDark,
            ),
          );
        }
      } else if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Gagal menghitung IMT. Periksa kembali input Anda.'),
            backgroundColor: AppColors.error,
          ),
        );
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Terjadi kesalahan koneksi'),
            backgroundColor: AppColors.error,
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      drawer: const MainDrawer(activeRoute: 'kalkulator'),
      appBar: AppBar(
        title: const Text('Kalkulator IMT'),
        leading: Builder(
          builder: (ctx) => IconButton(
            tooltip: 'Buka menu navigasi',
            icon: const Icon(Icons.menu_rounded),
            onPressed: () => Scaffold.of(ctx).openDrawer(),
          ),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
        child: ResponsiveBody(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Input Card
              AppCard(
                padding: const EdgeInsets.all(20),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Row(
                        children: [
                          Icon(
                            Icons.monitor_weight_outlined,
                            color: AppColors.primaryDark,
                            size: 22,
                          ),
                          SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Hitung Indeks Massa Tubuh',
                              style: TextStyle(
                                fontSize: 16.5,
                                fontWeight: FontWeight.w800,
                                color: AppColors.textPrimary,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      const Text(
                        'Masukkan berat dan tinggi badan untuk mengetahui status IMT sesuai klasifikasi Kemenkes RI.',
                        style: TextStyle(
                          fontSize: 13,
                          color: AppColors.textSecondary,
                          height: 1.45,
                        ),
                      ),
                      const SizedBox(height: 20),

                      const ExcludeSemantics(
                        child: Text(
                          'Berat Badan',
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w600,
                            color: AppColors.textPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(height: 7),
                      Semantics(
                        label: 'Berat Badan dalam kilogram',
                        child: TextFormField(
                          controller: _bbController,
                          keyboardType: const TextInputType.numberWithOptions(decimal: true),
                          textInputAction: TextInputAction.next,
                          decoration: const InputDecoration(
                            hintText: 'Contoh: 65',
                            suffixText: 'kg',
                            prefixIcon: Icon(Icons.scale_outlined),
                          ),
                          validator: (val) {
                            if (val == null || val.trim().isEmpty) {
                              return 'Berat badan wajib diisi';
                            }
                            final numVal = double.tryParse(val.trim().replaceAll(',', '.'));
                            if (numVal == null || numVal <= 0) {
                              return 'Harus berupa angka positif';
                            }
                            if (numVal < 30 || numVal > 200) {
                              return 'Rentang wajar: 30–200 kg';
                            }
                            return null;
                          },
                        ),
                      ),
                      const SizedBox(height: 16),

                      const ExcludeSemantics(
                        child: Text(
                          'Tinggi Badan',
                          style: TextStyle(
                            fontSize: 13.5,
                            fontWeight: FontWeight.w600,
                            color: AppColors.textPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(height: 7),
                      Semantics(
                        label: 'Tinggi Badan dalam sentimeter',
                        child: TextFormField(
                          controller: _tbController,
                          keyboardType: const TextInputType.numberWithOptions(decimal: true),
                          textInputAction: TextInputAction.done,
                          onFieldSubmitted: (_) => _calculate(save: false),
                          decoration: const InputDecoration(
                            hintText: 'Contoh: 165',
                            suffixText: 'cm',
                            prefixIcon: Icon(Icons.height_rounded),
                          ),
                          validator: (val) {
                            if (val == null || val.trim().isEmpty) {
                              return 'Tinggi badan wajib diisi';
                            }
                            final numVal = double.tryParse(val.trim().replaceAll(',', '.'));
                            if (numVal == null || numVal <= 0) {
                              return 'Harus berupa angka positif';
                            }
                            if (numVal < 120 || numVal > 220) {
                              return 'Rentang wajar: 120–220 cm';
                            }
                            return null;
                          },
                        ),
                      ),
                      const SizedBox(height: 22),

                      ElevatedButton.icon(
                        onPressed: _isLoading ? null : () => _calculate(save: false),
                        icon: _isLoading
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(
                                  color: Colors.white,
                                  strokeWidth: 2.2,
                                  semanticsLabel: 'Menghitung IMT',
                                ),
                              )
                            : const Icon(Icons.calculate_outlined),
                        label: Text(_isLoading ? 'Menghitung...' : 'Hitung IMT'),
                      ),
                    ],
                  ),
                ),
              ),

              if (_result != null) ...[
                const SizedBox(height: 20),
                Semantics(
                  container: true,
                  liveRegion: true,
                  child: _buildResultCard(_result!),
                ),
              ],

              const SizedBox(height: 20),

              // Panduan Klasifikasi Singkat
              AppCard(
                padding: const EdgeInsets.all(18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Klasifikasi IMT Kemenkes RI (Asia Dewasa)',
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppColors.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 12),
                    _buildLegendRow('< 18,5', 'Kurang', const Color(0xFFFB923C)),
                    _buildLegendRow('18,5 – 22,9', 'Normal', const Color(0xFF22C55E)),
                    _buildLegendRow('23,0 – 24,9', 'Berat badan lebih', const Color(0xFFF59E0B)),
                    _buildLegendRow('25,0 – 29,9', 'Obesitas I', const Color(0xFFEF4444)),
                    _buildLegendRow('≥ 30,0', 'Obesitas II', const Color(0xFF991B1B)),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildResultCard(Map<String, dynamic> result) {
    final imtVal = (result['imt'] as num).toDouble();
    final klasifikasi = (result['klasifikasi_imt'] ?? '-').toString();
    final style = AppFormatters.imtColors(klasifikasi);

    return AppCard(
      padding: const EdgeInsets.all(24),
      radius: 22,
      child: Column(
        children: [
          const Text(
            'Hasil IMT Anda',
            style: TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: AppColors.textSecondary,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            imtVal.toStringAsFixed(1),
            style: const TextStyle(
              fontSize: 48,
              fontWeight: FontWeight.w800,
              color: AppColors.primaryDark,
              letterSpacing: -1,
              fontFeatures: [FontFeature.tabularFigures()],
            ),
          ),
          const SizedBox(height: 8),
          StatusPill(
            label: klasifikasi.toUpperCase(),
            fg: style.fg,
            bg: style.bg,
            border: style.border,
          ),
          const SizedBox(height: 22),
          ImtScaleBar(imt: imtVal),
          const SizedBox(height: 16),
          const Text(
            'Hasil ini mengacu pada klasifikasi IMT Kemenkes RI.',
            style: TextStyle(fontSize: 12.5, color: AppColors.textMuted),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: _isLoading ? null : () => _calculate(save: true),
              icon: const Icon(Icons.save_outlined, size: 18),
              label: const Text('Simpan ke Profil Saya'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLegendRow(String range, String label, Color dot) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          Container(
            width: 10,
            height: 10,
            decoration: BoxDecoration(color: dot, shape: BoxShape.circle),
          ),
          const SizedBox(width: 10),
          ConstrainedBox(
            constraints: const BoxConstraints(minWidth: 92),
            child: Text(
              range,
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: AppColors.textPrimary,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              label,
              style: const TextStyle(
                fontSize: 13,
                color: AppColors.textSecondary,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
