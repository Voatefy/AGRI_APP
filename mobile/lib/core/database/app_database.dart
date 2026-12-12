
import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';

class AppDatabase {
  AppDatabase._internal();

  static final AppDatabase instance = AppDatabase._internal();

  static Database? _database;

  Future<Database> get database async {
    if (_database != null) {
      return _database!;
    }

    _database = await _initDatabase();
    return _database!;
  }

  Future<Database> _initDatabase() async {
    final databasePath = await getDatabasesPath();
    final path = join(databasePath, 'voliko.db');

    return openDatabase(
      path,
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE parcelles (
            id TEXT PRIMARY KEY,
            nom TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            superficie_ha REAL,
            localite TEXT,
            is_archived INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
          )
        ''');
      },
    );
  }

  // Enregistrer une parcelle
  Future<void> insertParcelle(Map<String, dynamic> parcelle) async {
    final db = await database;

    await db.insert(
      'parcelles',
      parcelle,
      conflictAlgorithm: ConflictAlgorithm.abort,
    );
  }

  // Récupérer les parcelles non archivées
  Future<List<Map<String, dynamic>>> getParcelles() async {
    final db = await database;

    return db.query(
      'parcelles',
      where: 'is_archived = ?',
      whereArgs: [0],
      orderBy: 'created_at DESC',
    );
  }

  // Récupérer une parcelle par son identifiant
  Future<Map<String, dynamic>?> getParcelleById(String id) async {
    final db = await database;

    final results = await db.query(
      'parcelles',
      where: 'id = ?',
      whereArgs: [id],
      limit: 1,
    );

    if (results.isEmpty) {
      return null;
    }

    return results.first;
  }

  // Modifier une parcelle
  Future<int> updateParcelle(
    String id,
    Map<String, dynamic> parcelle,
  ) async {
    final db = await database;

    return db.update(
      'parcelles',
      parcelle,
      where: 'id = ? AND is_archived = ?',
      whereArgs: [id, 0],
    );
  }

  // Archiver une parcelle
  Future<int> archiveParcelle(String id) async {
    final db = await database;

    return db.update(
      'parcelles',
      {
        'is_archived': 1,
        'updated_at': DateTime.now().toIso8601String(),
      },
      where: 'id = ? AND is_archived = ?',
      whereArgs: [id, 0],
    );
  }
}
