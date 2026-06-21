import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/main_region.dart';

void main() {
  group('MainRegion', () {
    final json = {'name': 'kanto', 'url': 'https://pokeapi.co/api/v2/region/1/'};

    test('fromJson creates instance correctly', () {
      final region = MainRegion.fromJson(json);
      expect(region.name, 'kanto');
      expect(region.url, 'https://pokeapi.co/api/v2/region/1/');
    });

    test('toJson returns correct map', () {
      final region = MainRegion(name: 'kanto', url: 'https://pokeapi.co/api/v2/region/1/');
      final result = region.toJson();
      expect(result['name'], 'kanto');
      expect(result['url'], 'https://pokeapi.co/api/v2/region/1/');
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final region = MainRegion.fromRawJson(rawJson);
      expect(region.name, 'kanto');
      expect(region.url, 'https://pokeapi.co/api/v2/region/1/');
    });

    test('toRawJson returns valid JSON string', () {
      final region = MainRegion(name: 'kanto', url: 'https://pokeapi.co/api/v2/region/1/');
      final rawJson = region.toRawJson();
      final decoded = jsonDecode(rawJson);
      expect(decoded['name'], 'kanto');
      expect(decoded['url'], 'https://pokeapi.co/api/v2/region/1/');
    });

    test('roundtrip fromJson -> toJson preserves data', () {
      final region = MainRegion.fromJson(json);
      final result = region.toJson();
      expect(result, json);
    });

    test('roundtrip fromRawJson -> toRawJson preserves data', () {
      final rawJson = jsonEncode(json);
      final region = MainRegion.fromRawJson(rawJson);
      final resultRaw = region.toRawJson();
      expect(jsonDecode(resultRaw), json);
    });
  });
}
