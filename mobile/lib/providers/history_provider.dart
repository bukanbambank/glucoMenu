import 'dart:convert';
import 'package:flutter/material.dart';
import '../core/api_client.dart';

class HistoryProvider extends ChangeNotifier {
  bool _isLoading = false;
  bool get isLoading => _isLoading;

  bool _isLoadingMore = false;
  bool get isLoadingMore => _isLoadingMore;

  String? _errorMessage;
  String? get errorMessage => _errorMessage;

  List<dynamic> _items = [];
  List<dynamic> get items => _items;

  int _currentPage = 1;
  bool _hasMore = true;
  bool get hasMore => _hasMore;

  void clear() {
    _items = [];
    _currentPage = 1;
    _hasMore = true;
    _errorMessage = null;
    notifyListeners();
  }

  Future<void> fetchHistory({bool isRefresh = false}) async {
    if (isRefresh) {
      _currentPage = 1;
      _hasMore = true;
      _items.clear();
      _isLoading = true;
      _errorMessage = null;
      notifyListeners();
    } else {
      if (!_hasMore || _isLoadingMore) return;
      _isLoadingMore = true;
      notifyListeners();
    }

    try {
      final response = await ApiClient.get('/recommendations?page=$_currentPage');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final fetchedItems = data['items'] as List;
        
        if (fetchedItems.isNotEmpty) {
          _items.addAll(fetchedItems);
          _currentPage++;
        } else {
          _hasMore = false;
        }
      } else {
        if (isRefresh) {
          _errorMessage = "Gagal mengambil data riwayat";
        }
      }
    } catch (e) {
      if (isRefresh) {
        _errorMessage = "Terjadi kesalahan koneksi";
      }
    }

    _isLoading = false;
    _isLoadingMore = false;
    notifyListeners();
  }
}
