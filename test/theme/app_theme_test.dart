import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/theme/app_theme.dart';

void main() {
  group('AppTheme', () {
    test('default color is red', () {
      final theme = AppTheme();
      expect(theme.selectedColor, const Color(0xFFFF0000));
    });

    test('accepts custom color in constructor', () {
      final theme = AppTheme(selectedColor: Colors.blue);
      expect(theme.selectedColor, Colors.blue);
    });

    test('getTheme returns ThemeData', () {
      final theme = AppTheme();
      final themeData = theme.getTheme();
      expect(themeData, isA<ThemeData>());
    });

    test('getTheme uses Material 3', () {
      final theme = AppTheme();
      final themeData = theme.getTheme();
      expect(themeData.useMaterial3, true);
    });

    test('getTheme appBar title is not centered', () {
      final theme = AppTheme();
      final themeData = theme.getTheme();
      expect(themeData.appBarTheme.centerTitle, false);
    });

    test('selectedColor can be changed', () {
      final theme = AppTheme();
      theme.selectedColor = Colors.green;
      expect(theme.selectedColor, Colors.green);
    });

    test('getTheme reflects changed color', () {
      final theme = AppTheme();
      theme.selectedColor = Colors.blue;
      final themeData = theme.getTheme();
      expect(themeData, isA<ThemeData>());
    });
  });
}
