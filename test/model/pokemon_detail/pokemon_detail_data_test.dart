import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_data.dart';

void main() {
  group('PokemonDetailData', () {
    final json = {
      'abilities': [
        {
          'ability': {'name': 'overgrow', 'url': 'https://pokeapi.co/api/v2/ability/65/'},
          'is_hidden': false,
        },
        {
          'ability': {'name': 'chlorophyll', 'url': 'https://pokeapi.co/api/v2/ability/34/'},
          'is_hidden': true,
        },
      ],
      'height': 7,
      'id': 1,
      'name': 'bulbasaur',
      'stats': [
        {
          'base_stat': 45,
          'stat': {'name': 'hp', 'url': 'https://pokeapi.co/api/v2/stat/1/'},
        },
        {
          'base_stat': 49,
          'stat': {'name': 'attack', 'url': 'https://pokeapi.co/api/v2/stat/2/'},
        },
      ],
      'types': [
        {
          'type': {'name': 'grass', 'url': 'https://pokeapi.co/api/v2/type/12/'},
        },
        {
          'type': {'name': 'poison', 'url': 'https://pokeapi.co/api/v2/type/4/'},
        },
      ],
      'weight': 69,
    };

    test('fromJson creates instance with all fields', () {
      final data = PokemonDetailData.fromJson(json);
      expect(data.id, 1);
      expect(data.name, 'bulbasaur');
      expect(data.height, 7);
      expect(data.weight, 69);
      expect(data.abilities?.length, 2);
      expect(data.stats?.length, 2);
      expect(data.types?.length, 2);
    });

    test('fromJson handles null abilities', () {
      final data = PokemonDetailData.fromJson({...json, 'abilities': null});
      expect(data.abilities, isEmpty);
    });

    test('fromJson handles null stats', () {
      final data = PokemonDetailData.fromJson({...json, 'stats': null});
      expect(data.stats, isEmpty);
    });

    test('fromJson handles null types', () {
      final data = PokemonDetailData.fromJson({...json, 'types': null});
      expect(data.types, isEmpty);
    });

    test('fromJson handles empty map', () {
      final data = PokemonDetailData.fromJson({});
      expect(data.id, isNull);
      expect(data.name, isNull);
      expect(data.height, isNull);
      expect(data.weight, isNull);
      expect(data.abilities, isEmpty);
      expect(data.stats, isEmpty);
      expect(data.types, isEmpty);
    });

    test('toJson returns correct map', () {
      final data = PokemonDetailData.fromJson(json);
      final result = data.toJson();
      expect(result['id'], 1);
      expect(result['name'], 'bulbasaur');
      expect(result['height'], 7);
      expect(result['weight'], 69);
    });

    test('roundtrip fromJson -> toJson preserves data', () {
      final data = PokemonDetailData.fromJson(json);
      final result = data.toJson();
      expect(result, json);
    });

    test('fromRawJson parses JSON string', () {
      final rawJson = jsonEncode(json);
      final data = PokemonDetailData.fromRawJson(rawJson);
      expect(data.id, 1);
      expect(data.name, 'bulbasaur');
    });

    test('toRawJson returns valid JSON string', () {
      final data = PokemonDetailData.fromJson(json);
      final rawJson = data.toRawJson();
      final decoded = jsonDecode(rawJson);
      expect(decoded['id'], 1);
      expect(decoded['name'], 'bulbasaur');
    });
  });

  group('Ability', () {
    test('fromJson creates instance correctly', () {
      final json = {
        'ability': {'name': 'overgrow', 'url': 'https://pokeapi.co/api/v2/ability/65/'},
        'is_hidden': false,
      };
      final ability = Ability.fromJson(json);
      expect(ability.ability?.name, 'overgrow');
      expect(ability.isHidden, false);
    });

    test('fromJson handles null ability', () {
      final ability = Ability.fromJson({'ability': null, 'is_hidden': true});
      expect(ability.ability, isNull);
      expect(ability.isHidden, true);
    });

    test('toJson returns correct map', () {
      final ability = Ability.fromJson({
        'ability': {'name': 'overgrow', 'url': 'https://pokeapi.co/api/v2/ability/65/'},
        'is_hidden': false,
      });
      final result = ability.toJson();
      expect(result['ability']['name'], 'overgrow');
      expect(result['is_hidden'], false);
    });
  });

  group('Stat', () {
    test('fromJson creates instance correctly', () {
      final json = {
        'base_stat': 45,
        'stat': {'name': 'hp', 'url': 'https://pokeapi.co/api/v2/stat/1/'},
      };
      final stat = Stat.fromJson(json);
      expect(stat.baseStat, 45);
      expect(stat.stat?.name, 'hp');
    });

    test('fromJson handles null stat', () {
      final stat = Stat.fromJson({'base_stat': 100, 'stat': null});
      expect(stat.baseStat, 100);
      expect(stat.stat, isNull);
    });

    test('toJson returns correct map', () {
      final stat = Stat.fromJson({
        'base_stat': 45,
        'stat': {'name': 'hp', 'url': 'https://pokeapi.co/api/v2/stat/1/'},
      });
      final result = stat.toJson();
      expect(result['base_stat'], 45);
      expect(result['stat']['name'], 'hp');
    });
  });

  group('Type', () {
    test('fromJson creates instance correctly', () {
      final json = {
        'type': {'name': 'grass', 'url': 'https://pokeapi.co/api/v2/type/12/'},
      };
      final type = Type.fromJson(json);
      expect(type.type?.name, 'grass');
    });

    test('fromJson handles null type', () {
      final type = Type.fromJson({'type': null});
      expect(type.type, isNull);
    });

    test('toJson returns correct map', () {
      final type = Type.fromJson({
        'type': {'name': 'grass', 'url': 'https://pokeapi.co/api/v2/type/12/'},
      });
      final result = type.toJson();
      expect(result['type']['name'], 'grass');
    });
  });
}
