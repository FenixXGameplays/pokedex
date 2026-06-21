import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_evolution/pokemon_evolution.dart';

void main() {
  group('PokemonUrlEvolution', () {
    final json = {
      'evolution_chain': {
        'url': 'https://pokeapi.co/api/v2/evolution-chain/1/',
      },
    };

    test('fromJson creates instance correctly', () {
      final evolution = PokemonUrlEvolution.fromJson(json);
      expect(evolution.evolutionChain?.url, 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('fromJson handles null evolution_chain', () {
      final evolution = PokemonUrlEvolution.fromJson({'evolution_chain': null});
      expect(evolution.evolutionChain, isNull);
    });

    test('fromJson handles empty map', () {
      final evolution = PokemonUrlEvolution.fromJson({});
      expect(evolution.evolutionChain, isNull);
    });

    test('toJson returns correct map', () {
      final evolution = PokemonUrlEvolution.fromJson(json);
      final result = evolution.toJson();
      expect(result['evolution_chain']['url'], 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('roundtrip preserves data', () {
      final evolution = PokemonUrlEvolution.fromJson(json);
      expect(evolution.toJson(), json);
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final evolution = PokemonUrlEvolution.fromRawJson(rawJson);
      expect(evolution.evolutionChain?.url, 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('toRawJson returns valid JSON string', () {
      final evolution = PokemonUrlEvolution.fromJson(json);
      final rawJson = evolution.toRawJson();
      expect(jsonDecode(rawJson), json);
    });
  });
}
