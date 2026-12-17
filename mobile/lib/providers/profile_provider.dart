import 'dart:convert';
import 'package:flutter/material.dart';
import '../core/api_client.dart';
import 'auth_provider.dart';

class ProfileProvider extends ChangeNotifier {
  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  void _setLoading(bool value) {
    _isLoading = value;
    notifyListeners();
  }

  Map<String, dynamic>? _profileData;
  Map<String, dynamic>? get profileData => _profileData;

  void clear() {
    _profileData = null;
    _errorMessage = null;
    notifyListeners();
  }

  Future<void> fetchProfile() async {
    _setLoading(true);
    _errorMessage = null;

    try {
      final response = await ApiClient.get('/profile');
      if (response.statusCode == 200) {
        _profileData = jsonDecode(response.body);
      } else {
        _errorMessage = 'Gagal memuat profil';
      }
    } catch (e) {
      _errorMessage = 'Terjadi kesalahan koneksi';
    }

    _setLoading(false);
  }

  Future<bool> saveProfile({
    required int usia,
    required String jenisKelamin,
    required double beratBadan,
    required double tinggiBadan,
    required String tingkatAktivitas,
    required AuthProvider authProvider,
  }) async {
    _setLoading(true);
    _errorMessage = null;

    try {
      final response = await ApiClient.put('/profile', body: {
        'usia': usia,
        'jenis_kelamin': jenisKelamin,
        'berat_badan': beratBadan,
        'tinggi_badan': tinggiBadan,
        'tingkat_aktivitas': tingkatAktivitas,
      });

      if (response.statusCode == 200) {
        // Trigger re-check status di AuthProvider agar berpindah ke S3
        // karena profil sudah lengkap
        await authProvider.checkStatus();
        _setLoading(false);
        return true;
      } else {
        final data = jsonDecode(response.body);
        _errorMessage = data['detail'] ?? 'Gagal menyimpan profil';
        _setLoading(false);
        return false;
      }
    } catch (e) {
      _errorMessage = 'Terjadi kesalahan koneksi';
      _setLoading(false);
      return false;
    }
  }
}
