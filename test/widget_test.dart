import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:pokedex/controller/pokemon_controller.dart';
import 'package:pokedex/theme/app_theme.dart';

void main() {
  setUp(() {
    Get.testMode = true;
  });

  test('MyApp initializes PokemonController with correct defaults', () {
    final ctrl = PokemonController();
    expect(ctrl.loading, false);
    expect(ctrl.firstLoading, false);
    expect(ctrl.typeFilter, 'All');
    expect(ctrl.orderFilter, 'Id');
    expect(ctrl.pokemonsDetails, isEmpty);
  });

  test('AppTheme produces a valid ThemeData', () {
    final theme = AppTheme();
    final themeData = theme.getTheme();
    expect(themeData.useMaterial3, true);
    expect(themeData.appBarTheme.centerTitle, false);
  });
}
