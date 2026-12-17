import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import '../core/api_client.dart';

class RecommendationProvider extends ChangeNotifier {
  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String _loadingMessage = "Menyiapkan data...";
  String get loadingMessage => _loadingMessage;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  Map<String, dynamic>? _recommendation;
  Map<String, dynamic>? get recommendation => _recommendation;

  String? _generatingSlotName;
  String? get generatingSlotName => _generatingSlotName;

  void clear() {
    _recommendation = null;
    _errorMessage = null;
    notifyListeners();
  }

  Timer? _loadingTimer;

  void _startPhasedLoading() {
    _isLoading = true;
    _errorMessage = null;
    _loadingMessage = "Menghitung target gizi...";
    notifyListeners();

    int step = 0;
    _loadingTimer = Timer.periodic(const Duration(seconds: 2), (timer) {
      step++;
      if (step == 1) {
        _loadingMessage = "Menyusun menu terbaik...";
      } else if (step == 2) {
        _loadingMessage = "Membuat penjelasan gizi...";
      } else if (step >= 3) {
        _loadingMessage = "Menyiapkan ilustrasi makanan...";
      }
      notifyListeners();
    });
  }

  void _stopPhasedLoading() {
    _loadingTimer?.cancel();
    _isLoading = false;
    notifyListeners();
  }

  Future<void> generateRecommendation() async {
    _startPhasedLoading();

    try {
      // Endpoint genai bisa memakan waktu hingga 15-20 detik
      final response = await ApiClient.post('/recommendations/generate');
      
      if (response.statusCode == 201 || response.statusCode == 200) {
        _recommendation = jsonDecode(response.body);
      } else {
        _errorMessage = "Gagal membuat rekomendasi: ${response.statusCode}";
      }
    } catch (e) {
      _errorMessage = "Terjadi kesalahan koneksi atau AI timeout. Gunakan menu alternatif.";
      // TODO: Kita bisa set fallback lokal di sini jika gagal
    } finally {
      _stopPhasedLoading();
    }
  }

  Future<void> regenerateSlot(int recId, String slotName) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await ApiClient.post('/recommendations/$recId/slots/$slotName/regenerate');
      if (response.statusCode == 200) {
        final newSlot = jsonDecode(response.body);
        if (_recommendation != null) {
          final slots = _recommendation!['slots'] as List;
          final index = slots.indexWhere((s) => s['slot_name'] == slotName);
          if (index != -1) {
            slots[index] = newSlot;
          }
          // Recalculate totals client-side or just re-fetch the detail. 
          // Re-fetching detail is safer to get updated totals.
          await _refreshDetail(recId);
          return;
        }
      } else {
        _errorMessage = "Gagal mengganti menu";
      }
    } catch (e) {
      _errorMessage = "Koneksi gagal";
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> regenerateAll(int recId) async {
    _startPhasedLoading();

    try {
      final response = await ApiClient.post('/recommendations/$recId/regenerate-all');
      if (response.statusCode == 200) {
        _recommendation = jsonDecode(response.body);
      } else {
        _errorMessage = "Gagal membuat ulang semua menu";
      }
    } catch (e) {
      _errorMessage = "Terjadi kesalahan saat membuat ulang menu.";
    } finally {
      _stopPhasedLoading();
    }
  }

  Future<bool> generateSlotImage(int recId, String slotName) async {
    _generatingSlotName = slotName;
    _errorMessage = null;
    notifyListeners();
    bool success = false;
    try {
      final response = await ApiClient.post('/recommendations/$recId/slots/$slotName/generate-image');
      if (response.statusCode == 200) {
        success = true;
        await _refreshDetail(recId);
      } else {
        try {
          final errData = jsonDecode(response.body);
          _errorMessage = errData['detail'] ?? "Gagal membuat gambar (Mungkin limit AI)";
        } catch (_) {
          _errorMessage = "Gagal membuat gambar (Mungkin limit AI)";
        }
      }
    } catch (e) {
      _errorMessage = "Terjadi kesalahan saat request gambar.";
    } finally {
      _generatingSlotName = null;
      notifyListeners();
    }
    return success;
  }

  Future<bool> saveRecommendation(int recId) async {
    _isLoading = true;
    notifyListeners();

    try {
      final response = await ApiClient.post('/recommendations/$recId/save');
      if (response.statusCode == 200) {
        // Berhasil simpan
        _isLoading = false;
        notifyListeners();
        return true;
      }
    } catch (e) {
      _errorMessage = "Gagal menyimpan rekomendasi";
    }
    
    _isLoading = false;
    notifyListeners();
    return false;
  }

  Future<void> _refreshDetail(int recId) async {
    try {
      final response = await ApiClient.get('/recommendations/$recId');
      if (response.statusCode == 200) {
        _recommendation = jsonDecode(response.body);
      }
    } catch (e) {
      // silent fail
    }
  }

  void clearData() {
    _recommendation = null;
    _errorMessage = null;
    notifyListeners();
  }

  Future<bool> loadExistingRecommendation(int recId) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await ApiClient.get('/recommendations/$recId');
      if (response.statusCode == 200) {
        _recommendation = jsonDecode(response.body);
        _isLoading = false;
        notifyListeners();
        return true;
      } else {
        _errorMessage = "Gagal memuat detail riwayat.";
      }
    } catch (e) {
      _errorMessage = "Terjadi kesalahan saat memuat riwayat.";
    }

    _isLoading = false;
    notifyListeners();
    return false;
  }
}
