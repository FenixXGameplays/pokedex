import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_evolution/chain.dart';

void main() {
  group('Chain', () {
    final json = {
      'evolves_to': [
        {
          'evolves_to': [
            {
              'evolves_to': [],
              'species': {'name': 'venusaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/3/'},
            }
          ],
          'species': {'name': 'ivysaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/2/'},
        }
      ],
      'species': {'name': 'bulbasaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/1/'},
    };

    test('fromJson creates instance with nested evolutions', () {
      final chain = Chain.fromJson(json);
      expect(chain.species?.name, 'bulbasaur');
      expect(chain.evolvesTo?.length, 1);
      expect(chain.evolvesTo?[0].species?.name, 'ivysaur');
      expect(chain.evolvesTo?[0].evolvesTo?[0].species?.name, 'venusaur');
    });

    test('fromJson handles null evolves_to', () {
      final chain = Chain.fromJson({
        'evolves_to': null,
        'species': {'name': 'eevee', 'url': 'https://pokeapi.co/api/v2/pokemon-species/133/'},
      });
      expect(chain.evolvesTo, isEmpty);
      expect(chain.species?.name, 'eevee');
    });

    test('fromJson handles null species', () {
      final chain = Chain.fromJson({'evolves_to': [], 'species': null});
      expect(chain.species, isNull);
      expect(chain.evolvesTo, isEmpty);
    });

    test('fromJson handles empty evolves_to', () {
      final chain = Chain.fromJson({
        'evolves_to': [],
        'species': {'name': 'venusaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/3/'},
      });
      expect(chain.evolvesTo, isEmpty);
    });

    test('toJson returns correct map', () {
      final chain = Chain.fromJson(json);
      final result = chain.toJson();
      expect(result['species']['name'], 'bulbasaur');
      expect(result['evolves_to'].length, 1);
    });

    test('roundtrip preserves data', () {
      final chain = Chain.fromJson(json);
      final result = chain.toJson();
      expect(result, json);
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final chain = Chain.fromRawJson(rawJson);
      expect(chain.species?.name, 'bulbasaur');
      expect(chain.evolvesTo?.length, 1);
    });
  });
}
