import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/species.dart';

void main() {
  group('Species', () {
    final json = {'name': 'bulbasaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/1/'};

    test('fromJson creates instance correctly', () {
      final species = Species.fromJson(json);
      expect(species.name, 'bulbasaur');
      expect(species.url, 'https://pokeapi.co/api/v2/pokemon-species/1/');
    });

    test('fromJson handles null values', () {
      final species = Species.fromJson({});
      expect(species.name, isNull);
      expect(species.url, isNull);
    });

    test('toJson returns correct map', () {
      final species = Species(name: 'pikachu', url: 'https://pokeapi.co/api/v2/pokemon-species/25/');
      final result = species.toJson();
      expect(result['name'], 'pikachu');
      expect(result['url'], 'https://pokeapi.co/api/v2/pokemon-species/25/');
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final species = Species.fromRawJson(rawJson);
      expect(species.name, 'bulbasaur');
    });

    test('toRawJson returns valid JSON string', () {
      final species = Species(name: 'bulbasaur', url: 'https://pokeapi.co/api/v2/pokemon-species/1/');
      final rawJson = species.toRawJson();
      final decoded = jsonDecode(rawJson);
      expect(decoded['name'], 'bulbasaur');
    });

    test('roundtrip preserves data', () {
      final species = Species.fromJson(json);
      final result = species.toJson();
      expect(result, json);
    });
  });
}
