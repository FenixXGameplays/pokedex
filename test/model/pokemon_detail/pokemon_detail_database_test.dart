import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_data.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_database.dart';

void main() {
  group('PokemonDetailDatabase', () {
    test('constructor sets default isCaptured to false', () {
      final db = PokemonDetailDatabase(idPokemon: 1);
      expect(db.isCaptured, false);
      expect(db.idPokemon, 1);
      expect(db.pokeData, isNull);
      expect(db.imageBytes, isNull);
    });

    test('constructor sets isCaptured when provided', () {
      final db = PokemonDetailDatabase(idPokemon: 25, isCaptured: true);
      expect(db.isCaptured, true);
      expect(db.idPokemon, 25);
    });

    test('toJson returns correct map with PokemonDetailData', () {
      final pokeData = PokemonDetailData(
        id: 1,
        name: 'bulbasaur',
        height: 7,
        weight: 69,
        abilities: [],
        stats: [],
        types: [],
      );
      final imageBytes = Uint8List.fromList([1, 2, 3]);
      final db = PokemonDetailDatabase(
        idPokemon: 1,
        pokeData: pokeData,
        imageBytes: imageBytes,
        isCaptured: true,
      );

      final result = db.toJson();
      expect(result['idPoke'], 1);
      expect(result['isCaptured'], 'true');
      expect(result['imageBytes'], imageBytes);
      expect(result['pokeData'], isA<String>());
    });

    test('toJson handles null pokeData', () {
      final db = PokemonDetailDatabase(idPokemon: 1);
      final result = db.toJson();
      expect(result['pokeData'], 'null');
      expect(result['idPoke'], 1);
      expect(result['isCaptured'], 'false');
    });

    test('isCaptured false serializes correctly', () {
      final db = PokemonDetailDatabase(idPokemon: 5, isCaptured: false);
      final result = db.toJson();
      expect(result['isCaptured'], 'false');
    });
  });
}
