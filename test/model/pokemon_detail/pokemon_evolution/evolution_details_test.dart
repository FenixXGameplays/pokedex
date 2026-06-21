import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_evolution/evolution_details.dart';

void main() {
  group('EvolutionDetails', () {
    final json = {
      'chain': {
        'evolves_to': [],
        'species': {'name': 'bulbasaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/1/'},
      },
      'id': 1,
    };

    test('fromJson creates instance correctly', () {
      final details = EvolutionDetails.fromJson(json);
      expect(details.id, 1);
      expect(details.chain?.species?.name, 'bulbasaur');
    });

    test('fromJson handles null chain', () {
      final details = EvolutionDetails.fromJson({'chain': null, 'id': 5});
      expect(details.chain, isNull);
      expect(details.id, 5);
    });

    test('fromJson handles empty map', () {
      final details = EvolutionDetails.fromJson({});
      expect(details.chain, isNull);
      expect(details.id, isNull);
    });

    test('toJson returns correct map', () {
      final details = EvolutionDetails.fromJson(json);
      final result = details.toJson();
      expect(result['id'], 1);
      expect(result['chain']['species']['name'], 'bulbasaur');
    });

    test('roundtrip preserves data', () {
      final details = EvolutionDetails.fromJson(json);
      expect(details.toJson(), json);
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final details = EvolutionDetails.fromRawJson(rawJson);
      expect(details.id, 1);
      expect(details.chain?.species?.name, 'bulbasaur');
    });

    test('toRawJson returns valid JSON string', () {
      final details = EvolutionDetails.fromJson(json);
      final rawJson = details.toRawJson();
      expect(jsonDecode(rawJson), json);
    });
  });
}
