import 'dart:convert';
import 'package:flutter/material.dart';
import '../core/api_client.dart';
import 'auth_provider.dart';

class DashboardProvider extends ChangeNotifier {
  bool _isLoading = true;
  bool get isLoading => _isLoading;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  String? _userName;
  String get userName => _userName ?? "Pengguna";

  Map<String, dynamic>? _nutritionNeeds;
  Map<String, dynamic>? get nutritionNeeds => _nutritionNeeds;

  Map<String, dynamic>? _todayMenu;
  Map<String, dynamic>? get todayMenu => _todayMenu;

  DateTime? _serverTime;
  DateTime get serverTime => _serverTime ?? DateTime.now();

  void clear() {
    _nutritionNeeds = null;
    _todayMenu = null;
    _errorMessage = null;
    _serverTime = null;
    _userName = null;
    notifyListeners();
  }

  Future<void> fetchDashboardData(AuthProvider auth) async {
    _setLoading(true);
    _errorMessage = null;

    if (auth.userName.isNotEmpty && auth.userName != "Pengguna") {
      _userName = auth.userName;
    }

    try {
      // 0. Fetch Profile for user name
      final profileResponse = await ApiClient.get('/profile');
      if (profileResponse.statusCode == 200) {
        final profileData = jsonDecode(profileResponse.body);
        if (profileData['nama_pengguna'] != null) {
          _userName = profileData['nama_pengguna'];
        }
      }

      // 0b. Fetch Server Time (untuk time-travel testing)
      final timeResponse = await ApiClient.get('/server-time');
      if (timeResponse.statusCode == 200) {
        final timeData = jsonDecode(timeResponse.body);
        _serverTime = DateTime.parse(timeData['current_time']);
      } else {
        _serverTime = DateTime.now();
      }

      // 1. Fetch Nutrition Needs
      final needsResponse = await ApiClient.get('/nutrition-needs');
      if (needsResponse.statusCode == 404 || needsResponse.statusCode == 422) {
        // Profil belum lengkap, paksa ke S2 via auth
        await auth.checkStatus();
        _setLoading(false);
        return;
      } else if (needsResponse.statusCode != 200) {
        _errorMessage = "Gagal mengambil data kebutuhan gizi.";
        _setLoading(false);
        return;
      }

      _nutritionNeeds = jsonDecode(needsResponse.body);

      // 2. Fetch History (terbaru) untuk melihat menu hari ini
      final historyResponse = await ApiClient.get('/recommendations?page=1');
      if (historyResponse.statusCode == 200) {
        final data = jsonDecode(historyResponse.body);
        final items = data['items'] as List;
        if (items.isNotEmpty) {
          final latest = items.first;
          // Cek apakah tanggal hari ini berdasarkan waktu server
          final createdAt = DateTime.parse(latest['created_at']);
          final now = _serverTime!;
          if (createdAt.year == now.year && createdAt.month == now.month && createdAt.day == now.day) {
            _todayMenu = latest;
          } else {
            _todayMenu = null;
          }
        } else {
          _todayMenu = null;
        }
      }

    } catch (e) {
      _errorMessage = 'Terjadi kesalahan koneksi';
    }

    _setLoading(false);
  }

  void _setLoading(bool value) {
    _isLoading = value;
    notifyListeners();
  }
}
