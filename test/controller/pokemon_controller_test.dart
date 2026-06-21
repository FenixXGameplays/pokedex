import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:get/get.dart';
import 'package:pokedex/controller/pokemon_controller.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_data.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_database.dart';
import 'package:pokedex/model/pokemon_detail/species.dart' as species_model;

PokemonDetailData makePokemon({
  required int id,
  required String name,
  required List<String> types,
  int height = 10,
  int weight = 100,
}) {
  return PokemonDetailData(
    id: id,
    name: name,
    height: height,
    weight: weight,
    abilities: [],
    stats: [],
    types: types
        .map((t) => Type(
            type: species_model.Species(
                name: t, url: 'https://pokeapi.co/api/v2/type/1/')))
        .toList(),
  );
}

void main() {
  late PokemonController controller;

  setUp(() {
    Get.testMode = true;
    controller = PokemonController();
  });

  group('PokemonController - initial state', () {
    test('loading is false initially', () {
      expect(controller.loading, false);
    });

    test('firstLoading is false initially', () {
      expect(controller.firstLoading, false);
    });

    test('typeFilter is "All" initially', () {
      expect(controller.typeFilter, 'All');
    });

    test('orderFilter is "Id" initially', () {
      expect(controller.orderFilter, 'Id');
    });

    test('typedSearch is empty initially', () {
      expect(controller.typedSearch, '');
    });

    test('pokemonsDetails is empty initially', () {
      expect(controller.pokemonsDetails, isEmpty);
    });

    test('pokemonsDetailsFiltered is empty initially', () {
      expect(controller.pokemonsDetailsFiltered, isEmpty);
    });

    test('pokemonDetailsCaptured is empty initially', () {
      expect(controller.pokemonDetailsCaptured, isEmpty);
    });

    test('typesPokemon contains expected types', () {
      expect(controller.typesPokemon, contains('All'));
      expect(controller.typesPokemon, contains('Fire'));
      expect(controller.typesPokemon, contains('Water'));
      expect(controller.typesPokemon, contains('Grass'));
      expect(controller.typesPokemon.length, 18);
    });

    test('orderType contains expected orders', () {
      expect(controller.orderType, ['Id', 'Ascendant', 'Descendant']);
    });

    test('baseUrl is correct', () {
      expect(controller.baseUrl, 'https://pokeapi.co/api/v2/');
    });
  });

  group('PokemonController - getPokemonsFilteredBySearch', () {
    setUp(() {
      controller.pokemonsDetails.addAll([
        makePokemon(id: 1, name: 'bulbasaur', types: ['grass']),
        makePokemon(id: 4, name: 'charmander', types: ['fire']),
        makePokemon(id: 7, name: 'squirtle', types: ['water']),
        makePokemon(id: 25, name: 'pikachu', types: ['electric']),
        makePokemon(id: 6, name: 'charizard', types: ['fire', 'flying']),
      ]);
    });

    test('empty search returns all pokemons', () {
      controller.getPokemonsFilteredBySearch('');
      expect(controller.pokemonsDetailsFiltered.length, 5);
      expect(controller.typedSearch, '');
    });

    test('search filters by name prefix', () {
      controller.getPokemonsFilteredBySearch('cha');
      expect(controller.pokemonsDetailsFiltered.length, 2);
      expect(
          controller.pokemonsDetailsFiltered.map((p) => p.name).toList(),
          containsAll(['charmander', 'charizard']));
      expect(controller.typedSearch, 'cha');
    });

    test('search is case insensitive (lowercased input)', () {
      controller.getPokemonsFilteredBySearch('Pik');
      // startsWith checks lowercase, so 'Pik'.toLowerCase() = 'pik'
      // 'pikachu'.startsWith('pik') = true
      expect(controller.pokemonsDetailsFiltered.length, 1);
      expect(controller.pokemonsDetailsFiltered[0].name, 'pikachu');
    });

    test('search with no matches returns empty list', () {
      controller.getPokemonsFilteredBySearch('xyz');
      expect(controller.pokemonsDetailsFiltered, isEmpty);
      expect(controller.typedSearch, 'xyz');
    });

    test('search for single pokemon', () {
      controller.getPokemonsFilteredBySearch('bulba');
      expect(controller.pokemonsDetailsFiltered.length, 1);
      expect(controller.pokemonsDetailsFiltered[0].name, 'bulbasaur');
    });

    test('clearing search restores all pokemons', () {
      controller.getPokemonsFilteredBySearch('cha');
      expect(controller.pokemonsDetailsFiltered.length, 2);
      controller.getPokemonsFilteredBySearch('');
      expect(controller.pokemonsDetailsFiltered.length, 5);
    });
  });

  group('PokemonController - updatePokemon', () {
    late PokemonDetailData pikachu;
    late PokemonDetailData bulbasaur;

    setUp(() {
      pikachu = makePokemon(id: 25, name: 'pikachu', types: ['electric']);
      bulbasaur = makePokemon(id: 1, name: 'bulbasaur', types: ['grass']);
    });

    test('adds pokemon to captured list', () {
      controller.updatePokemon(pikachu);
      expect(controller.pokemonDetailsCaptured, contains(pikachu));
    });

    test('removes pokemon from captured list if already present', () {
      controller.updatePokemon(pikachu);
      expect(controller.pokemonDetailsCaptured.length, 1);
      controller.updatePokemon(pikachu);
      expect(controller.pokemonDetailsCaptured, isEmpty);
    });

    test('captured list is sorted by id', () {
      controller.updatePokemon(pikachu);
      controller.updatePokemon(bulbasaur);
      expect(controller.pokemonDetailsCaptured[0].id, 1);
      expect(controller.pokemonDetailsCaptured[1].id, 25);
    });

    test('multiple captures and removes work correctly', () {
      final charmander =
          makePokemon(id: 4, name: 'charmander', types: ['fire']);
      controller.updatePokemon(pikachu);
      controller.updatePokemon(bulbasaur);
      controller.updatePokemon(charmander);
      expect(controller.pokemonDetailsCaptured.length, 3);

      controller.updatePokemon(bulbasaur);
      expect(controller.pokemonDetailsCaptured.length, 2);
      expect(controller.pokemonDetailsCaptured.map((p) => p.name).toList(),
          ['charmander', 'pikachu']);
    });
  });

  group('PokemonController - toggleTheme', () {
    test('changes appTheme selectedColor', () {
      controller.toggleTheme(const Color(0xFF78C850));
      expect(controller.appTheme.selectedColor, const Color(0xFF78C850));
    });

    test('default theme color is red', () {
      expect(controller.appTheme.selectedColor, const Color(0xFFFF0000));
    });
  });

  group('PokemonController - getPokemonsFilteredByOrder (web path)', () {
    setUp(() {
      controller.pokemonDetailsCapturedFiltered.addAll([
        makePokemon(id: 25, name: 'pikachu', types: ['electric']),
        makePokemon(id: 1, name: 'bulbasaur', types: ['grass']),
        makePokemon(id: 4, name: 'charmander', types: ['fire']),
      ]);
    });

    // Note: kIsWeb is false in test environment, so the web path
    // of getPokemonsFilteredByOrder won't execute.
    // We test the non-web (database) path instead.

    test('sets orderFilter correctly', () {
      controller.getPokemonsFilteredByOrder('Ascendant');
      expect(controller.orderFilter, 'Ascendant');
    });

    test('sets orderFilter to Descendant', () {
      controller.getPokemonsFilteredByOrder('Descendant');
      expect(controller.orderFilter, 'Descendant');
    });

    test('sets orderFilter to Id (default)', () {
      controller.getPokemonsFilteredByOrder('Id');
      expect(controller.orderFilter, 'Id');
    });
  });

  group('PokemonController - updateThemeFromCaptured', () {
    // kIsWeb is false in test environment, so updateThemeFromCaptured
    // iterates over pokemonDatabase (not pokemonDetailsCaptured).

    test('typeTheme is empty when no captured pokemons', () {
      controller.updateThemeFromCaptured();
      expect(controller.typeTheme, '');
    });

    test('typeTheme is set to dominant type', () {
      controller.pokemonDatabase.addAll([
        PokemonDetailDatabase(
            idPokemon: 1, pokeData: makePokemon(id: 1, name: 'bulbasaur', types: ['grass']), isCaptured: true),
        PokemonDetailDatabase(
            idPokemon: 2, pokeData: makePokemon(id: 2, name: 'ivysaur', types: ['grass']), isCaptured: true),
        PokemonDetailDatabase(
            idPokemon: 4, pokeData: makePokemon(id: 4, name: 'charmander', types: ['fire']), isCaptured: true),
      ]);
      controller.updateThemeFromCaptured();
      expect(controller.typeTheme, 'grass');
    });

    test('typeTheme is empty when types are tied', () {
      controller.pokemonDatabase.addAll([
        PokemonDetailDatabase(
            idPokemon: 1, pokeData: makePokemon(id: 1, name: 'bulbasaur', types: ['grass']), isCaptured: true),
        PokemonDetailDatabase(
            idPokemon: 4, pokeData: makePokemon(id: 4, name: 'charmander', types: ['fire']), isCaptured: true),
      ]);
      controller.updateThemeFromCaptured();
      expect(controller.typeTheme, '');
    });

    test('typeTheme with single captured pokemon', () {
      controller.pokemonDatabase.add(
        PokemonDetailDatabase(
            idPokemon: 25, pokeData: makePokemon(id: 25, name: 'pikachu', types: ['electric']), isCaptured: true),
      );
      controller.updateThemeFromCaptured();
      expect(controller.typeTheme, 'electric');
    });

    test('non-captured pokemons in database are ignored', () {
      controller.pokemonDatabase.addAll([
        PokemonDetailDatabase(
            idPokemon: 1, pokeData: makePokemon(id: 1, name: 'bulbasaur', types: ['grass']), isCaptured: false),
        PokemonDetailDatabase(
            idPokemon: 25, pokeData: makePokemon(id: 25, name: 'pikachu', types: ['electric']), isCaptured: true),
      ]);
      controller.updateThemeFromCaptured();
      expect(controller.typeTheme, 'electric');
    });
  });
}
