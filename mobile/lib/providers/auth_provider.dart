import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api_client.dart';

enum AuthStatus { unknown, unauthenticated, authenticatedProfileIncomplete, authenticatedProfileComplete }

class AuthProvider extends ChangeNotifier {
  AuthStatus _status = AuthStatus.unknown;
  AuthStatus get status => _status;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  bool _isLoading = false;
  bool get isLoading => _isLoading;

  String? _userName;
  String get userName => _userName ?? "Pengguna";

  AuthProvider() {
    checkStatus();
  }

  void _setLoading(bool value) {
    _isLoading = value;
    notifyListeners();
  }

  Future<void> checkStatus() async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString('access_token');
    
    if (token == null || token.isEmpty) {
      _status = AuthStatus.unauthenticated;
      notifyListeners();
      return;
    }

    // Verify token & check profile
    try {
      final response = await ApiClient.get('/profile');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['nama_pengguna'] != null) {
          _userName = data['nama_pengguna'];
        }
        if (data['is_complete'] == true) {
          _status = AuthStatus.authenticatedProfileComplete;
        } else {
          _status = AuthStatus.authenticatedProfileIncomplete;
        }
      } else if (response.statusCode == 404 || response.statusCode == 422) {
        // Profil belum lengkap
        _status = AuthStatus.authenticatedProfileIncomplete;
      } else {
        // Unauthorized
        _status = AuthStatus.unauthenticated;
        await logout();
      }
    } catch (e) {
      _status = AuthStatus.unauthenticated;
      await logout();
    }
    notifyListeners();
  }

  Future<bool> login(String email, String password) async {
    _setLoading(true);
    _errorMessage = null;

    try {
      final response = await ApiClient.post('/auth/login', body: {
        'email': email,
        'password': password,
      });

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['nama'] != null) {
          _userName = data['nama'];
        }
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('access_token', data['access_token']);
        
        await checkStatus();
        _setLoading(false);
        return true;
      } else {
        final data = jsonDecode(response.body);
        _errorMessage = data['detail'] ?? 'Login gagal';
        _setLoading(false);
        return false;
      }
    } catch (e) {
      _errorMessage = 'Terjadi kesalahan koneksi';
      _setLoading(false);
      return false;
    }
  }

  Future<bool> register(String nama, String email, String password, String confirmPassword) async {
    _setLoading(true);
    _errorMessage = null;

    try {
      final response = await ApiClient.post('/auth/register', body: {
        'nama': nama,
        'email': email,
        'password': password,
        'confirm_password': confirmPassword,
      });

      if (response.statusCode == 201) {
        final data = jsonDecode(response.body);
        if (data['nama'] != null) {
          _userName = data['nama'];
        }
        final prefs = await SharedPreferences.getInstance();
        await prefs.setString('access_token', data['access_token']);
        
        await checkStatus();
        _setLoading(false);
        return true;
      } else {
        final data = jsonDecode(response.body);
        _errorMessage = data['detail'] ?? 'Registrasi gagal';
        _setLoading(false);
        return false;
      }
    } catch (e) {
      _errorMessage = 'Terjadi kesalahan koneksi';
      _setLoading(false);
      return false;
    }
  }

  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('access_token');
    _userName = null;
    _status = AuthStatus.unauthenticated;
    notifyListeners();
  }
}
