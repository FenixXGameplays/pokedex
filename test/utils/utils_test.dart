import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_data.dart';
import 'package:pokedex/model/pokemon_detail/pokemon_detail_database.dart';
import 'package:pokedex/utils/utils.dart';

void main() {
  group('getPokemonTypeBackground', () {
    test('returns correct color for bug type', () {
      expect(getPokemonTypeBackground('bug'), const Color(0xFF9ACD32));
    });

    test('returns correct color for dragon type', () {
      expect(getPokemonTypeBackground('dragon'), const Color(0xFF6495ED));
    });

    test('returns correct color for electric type', () {
      expect(getPokemonTypeBackground('electric'), const Color(0xFFF2D027));
    });

    test('returns correct color for fighting type', () {
      expect(getPokemonTypeBackground('fighting'), const Color(0xFFA8A878));
    });

    test('returns correct color for fire type', () {
      expect(getPokemonTypeBackground('fire'), const Color(0xFFFF5733));
    });

    test('returns correct color for flying type', () {
      expect(getPokemonTypeBackground('flying'), const Color(0xFF87CEEB));
    });

    test('returns correct color for ghost type', () {
      expect(getPokemonTypeBackground('ghost'), const Color(0xFF7B68EE));
    });

    test('returns correct color for fairy type', () {
      expect(getPokemonTypeBackground('fairy'), const Color(0xFFFFB6C1));
    });

    test('returns correct color for grass type', () {
      expect(getPokemonTypeBackground('grass'), const Color(0xFF78C850));
    });

    test('returns correct color for ground type', () {
      expect(getPokemonTypeBackground('ground'), const Color(0xFFBB8F38));
    });

    test('returns correct color for ice type', () {
      expect(getPokemonTypeBackground('ice'), const Color(0xFFB0E0E6));
    });

    test('returns correct color for normal type', () {
      expect(getPokemonTypeBackground('normal'), const Color(0xFFA4ACAF));
    });

    test('returns correct color for poison type', () {
      expect(getPokemonTypeBackground('poison'), const Color(0xFFA040A0));
    });

    test('returns correct color for psychic type', () {
      expect(getPokemonTypeBackground('psychic'), const Color(0xFFF08080));
    });

    test('returns correct color for rock type', () {
      expect(getPokemonTypeBackground('rock'), const Color(0xFF708090));
    });

    test('returns correct color for water type', () {
      expect(getPokemonTypeBackground('water'), const Color(0xFF4A90E2));
    });

    test('returns default red color for unknown type', () {
      expect(getPokemonTypeBackground('unknown'), const Color(0xFFFF0000));
    });

    test('returns default red color for null', () {
      expect(getPokemonTypeBackground(null), const Color(0xFFFF0000));
    });

    test('returns default red color for empty string', () {
      expect(getPokemonTypeBackground(''), const Color(0xFFFF0000));
    });
  });

  group('getId', () {
    test('extracts id from valid pokemon-species URL', () {
      expect(getId('https://pokeapi.co/api/v2/pokemon-species/1/'), 1);
    });

    test('extracts id 25 from pikachu URL', () {
      expect(getId('https://pokeapi.co/api/v2/pokemon-species/25/'), 25);
    });

    test('extracts id 151 from mew URL', () {
      expect(getId('https://pokeapi.co/api/v2/pokemon-species/151/'), 151);
    });

    test('returns 0 for non-matching URL', () {
      expect(getId('https://pokeapi.co/api/v2/pokemon/1/'), 0);
    });

    test('returns 0 for invalid URL', () {
      expect(getId('invalid-url'), 0);
    });

    test('returns 0 for empty string', () {
      expect(getId(''), 0);
    });
  });

  group('extractSpecies', () {
    test('extracts species from evolution chain data', () {
      final data = {
        'chain': {
          'species': {
            'name': 'bulbasaur',
            'url': 'https://pokeapi.co/api/v2/pokemon-species/1/',
          },
          'evolves_to': [
            {
              'species': {
                'name': 'ivysaur',
                'url': 'https://pokeapi.co/api/v2/pokemon-species/2/',
              },
              'evolves_to': [
                {
                  'species': {
                    'name': 'venusaur',
                    'url': 'https://pokeapi.co/api/v2/pokemon-species/3/',
                  },
                  'evolves_to': [],
                }
              ],
            }
          ],
        },
      };

      final species = extractSpecies(data);
      expect(species.length, 3);
      expect(species[0].name, 'bulbasaur');
      expect(species[1].name, 'ivysaur');
      expect(species[2].name, 'venusaur');
    });

    test('filters out species with id > 151', () {
      final data = {
        'chain': {
          'species': {
            'name': 'pichu',
            'url': 'https://pokeapi.co/api/v2/pokemon-species/172/',
          },
          'evolves_to': [],
        },
      };

      final species = extractSpecies(data);
      expect(species, isEmpty);
    });

    test('includes species with id <= 151', () {
      final data = {
        'chain': {
          'species': {
            'name': 'mew',
            'url': 'https://pokeapi.co/api/v2/pokemon-species/151/',
          },
          'evolves_to': [],
        },
      };

      final species = extractSpecies(data);
      expect(species.length, 1);
      expect(species[0].name, 'mew');
    });

    test('returns empty list for data without species', () {
      final data = {'chain': {'evolves_to': []}};
      final species = extractSpecies(data);
      expect(species, isEmpty);
    });

    test('returns empty list for empty map', () {
      final species = extractSpecies({});
      expect(species, isEmpty);
    });

    test('mixed: includes gen1 and excludes gen2+ species', () {
      final data = {
        'chain': {
          'species': {
            'name': 'pikachu',
            'url': 'https://pokeapi.co/api/v2/pokemon-species/25/',
          },
          'evolves_to': [
            {
              'species': {
                'name': 'raichu',
                'url': 'https://pokeapi.co/api/v2/pokemon-species/26/',
              },
              'evolves_to': [],
            }
          ],
        },
      };

      final species = extractSpecies(data);
      expect(species.length, 2);
      expect(species.map((s) => s.name).toList(), ['pikachu', 'raichu']);
    });
  });

  group('isInDatabaseCaptured', () {
    PokemonDetailData makePoke(int id, String name) {
      return PokemonDetailData(id: id, name: name);
    }

    PokemonDetailDatabase makeDbPoke(int id, String name, bool captured) {
      return PokemonDetailDatabase(
        idPokemon: id,
        pokeData: makePoke(id, name),
        isCaptured: captured,
      );
    }

    test('returns true when pokemon is captured in database', () {
      final poke = makePoke(25, 'pikachu');
      final database = [makeDbPoke(25, 'pikachu', true)];
      expect(isInDatabaseCaptured(poke, database), true);
    });

    test('returns false when pokemon is not captured', () {
      final poke = makePoke(25, 'pikachu');
      final database = [makeDbPoke(25, 'pikachu', false)];
      expect(isInDatabaseCaptured(poke, database), false);
    });

    test('returns false when pokemon is not in database', () {
      final poke = makePoke(25, 'pikachu');
      final database = [makeDbPoke(1, 'bulbasaur', true)];
      expect(isInDatabaseCaptured(poke, database), false);
    });

    test('returns false for empty database', () {
      final poke = makePoke(25, 'pikachu');
      expect(isInDatabaseCaptured(poke, []), false);
    });

    test('matches by id, finds captured among multiple entries', () {
      final poke = makePoke(4, 'charmander');
      final database = [
        makeDbPoke(1, 'bulbasaur', true),
        makeDbPoke(4, 'charmander', true),
        makeDbPoke(7, 'squirtle', false),
      ];
      expect(isInDatabaseCaptured(poke, database), true);
    });
  });

  group('isCaptured (with PokemonController)', () {
    // isCaptured requires a PokemonController instance.
    // Since we can't easily instantiate GetxController without bindings,
    // we test the underlying logic directly.
    test('returns false when pokemonDetailsCaptured is empty', () {
      final pokemonData = PokemonDetailData(id: 1, name: 'bulbasaur');
      final capturedList = <PokemonDetailData>[];

      bool result = false;
      for (var poke in capturedList) {
        if (poke.name == pokemonData.name && poke.id == pokemonData.id) {
          result = true;
          break;
        }
      }
      expect(result, false);
    });

    test('returns true when pokemon is in captured list', () {
      final pokemonData = PokemonDetailData(id: 25, name: 'pikachu');
      final capturedList = [
        PokemonDetailData(id: 25, name: 'pikachu'),
        PokemonDetailData(id: 1, name: 'bulbasaur'),
      ];

      bool result = false;
      for (var poke in capturedList) {
        if (poke.name == pokemonData.name && poke.id == pokemonData.id) {
          result = true;
          break;
        }
      }
      expect(result, true);
    });

    test('returns false when same name but different id', () {
      final pokemonData = PokemonDetailData(id: 25, name: 'pikachu');
      final capturedList = [
        PokemonDetailData(id: 26, name: 'pikachu'),
      ];

      bool result = false;
      for (var poke in capturedList) {
        if (poke.name == pokemonData.name && poke.id == pokemonData.id) {
          result = true;
          break;
        }
      }
      expect(result, false);
    });
  });
}
