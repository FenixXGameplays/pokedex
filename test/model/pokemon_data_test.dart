import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_data.dart';
import 'package:pokedex/model/main_region.dart';

void main() {
  group('PokemonData', () {
    final json = {
      'main_region': {'name': 'kanto', 'url': 'https://pokeapi.co/api/v2/region/1/'},
      'name': 'generation-i',
      'pokemon_species': [
        {'name': 'bulbasaur', 'url': 'https://pokeapi.co/api/v2/pokemon-species/1/'},
        {'name': 'charmander', 'url': 'https://pokeapi.co/api/v2/pokemon-species/4/'},
      ],
      'types': [
        {'name': 'normal', 'url': 'https://pokeapi.co/api/v2/type/1/'},
      ],
    };

    test('fromJson creates instance with all fields', () {
      final data = PokemonData.fromJson(json);
      expect(data.name, 'generation-i');
      expect(data.mainRegion?.name, 'kanto');
      expect(data.pokemonSpecies?.length, 2);
      expect(data.pokemonSpecies?[0].name, 'bulbasaur');
      expect(data.pokemonSpecies?[1].name, 'charmander');
      expect(data.types?.length, 1);
      expect(data.types?[0].name, 'normal');
    });

    test('fromJson handles null main_region', () {
      final jsonNull = {...json, 'main_region': null};
      final data = PokemonData.fromJson(jsonNull);
      expect(data.mainRegion, isNull);
    });

    test('fromJson handles null pokemon_species', () {
      final jsonNull = {...json, 'pokemon_species': null};
      final data = PokemonData.fromJson(jsonNull);
      expect(data.pokemonSpecies, isEmpty);
    });

    test('fromJson handles null types', () {
      final jsonNull = {...json, 'types': null};
      final data = PokemonData.fromJson(jsonNull);
      expect(data.types, isEmpty);
    });

    test('toJson returns correct map', () {
      final data = PokemonData(
        mainRegion: MainRegion(name: 'kanto', url: 'https://pokeapi.co/api/v2/region/1/'),
        name: 'generation-i',
        pokemonSpecies: [
          MainRegion(name: 'bulbasaur', url: 'https://pokeapi.co/api/v2/pokemon-species/1/'),
        ],
        types: [],
      );
      final result = data.toJson();
      expect(result['name'], 'generation-i');
      expect(result['main_region']['name'], 'kanto');
      expect(result['pokemon_species'].length, 1);
      expect(result['types'], isEmpty);
    });

    test('toJson handles null pokemonSpecies', () {
      final data = PokemonData(
        mainRegion: null,
        name: 'test',
        pokemonSpecies: null,
        types: null,
      );
      final result = data.toJson();
      expect(result['main_region'], isNull);
      expect(result['pokemon_species'], isEmpty);
      expect(result['types'], isEmpty);
    });

    test('roundtrip fromJson -> toJson preserves data', () {
      final data = PokemonData.fromJson(json);
      final result = data.toJson();
      expect(result, json);
    });
  });
}
