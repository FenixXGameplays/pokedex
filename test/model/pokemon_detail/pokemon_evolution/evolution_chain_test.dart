import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_evolution/evolution_chain.dart';

void main() {
  group('EvolutionChain', () {
    final json = {'url': 'https://pokeapi.co/api/v2/evolution-chain/1/'};

    test('fromJson creates instance correctly', () {
      final chain = EvolutionChain.fromJson(json);
      expect(chain.url, 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('fromJson handles null url', () {
      final chain = EvolutionChain.fromJson({});
      expect(chain.url, isNull);
    });

    test('toJson returns correct map', () {
      final chain = EvolutionChain(url: 'https://pokeapi.co/api/v2/evolution-chain/1/');
      final result = chain.toJson();
      expect(result['url'], 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final chain = EvolutionChain.fromRawJson(rawJson);
      expect(chain.url, 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('toRawJson returns valid JSON string', () {
      final chain = EvolutionChain(url: 'https://pokeapi.co/api/v2/evolution-chain/1/');
      final rawJson = chain.toRawJson();
      final decoded = jsonDecode(rawJson);
      expect(decoded['url'], 'https://pokeapi.co/api/v2/evolution-chain/1/');
    });

    test('roundtrip preserves data', () {
      final chain = EvolutionChain.fromJson(json);
      expect(chain.toJson(), json);
    });
  });
}
