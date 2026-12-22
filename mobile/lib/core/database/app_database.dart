
import 'dart:convert';

import 'package:path/path.dart';
import 'package:sqflite/sqflite.dart';
import 'package:uuid/uuid.dart';

import '../../features/parcels/models/parcelle.dart';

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
      version: 4,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE parcelles (
            id TEXT PRIMARY KEY,
            nom TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            polygon_geojson TEXT,
            superficie_ha REAL,
            localite TEXT,
            is_archived INTEGER NOT NULL DEFAULT 0,
            source_localisation TEXT NOT NULL DEFAULT 'GPS',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
          )
        ''');
        await db.execute('''
          CREATE TABLE analyses (
            id TEXT PRIMARY KEY,
            parcelle_id TEXT,
            requested_at TEXT NOT NULL,
            request_json TEXT NOT NULL,
            result_json TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
          )
        ''');
      },

      onUpgrade: (db, oldVersion, newVersion) async {
        if (oldVersion < 2) {
          await db.execute('''
            ALTER TABLE parcelles
            ADD COLUMN source_localisation TEXT NOT NULL DEFAULT 'GPS'
          ''');
        }
        
        if (oldVersion < 3) {
          await db.execute('''
            ALTER TABLE parcelles
            ADD COLUMN polygon_geojson TEXT
          ''');
        }

        if (oldVersion < 4) {
          await db.execute('''
            CREATE TABLE IF NOT EXISTS analyses (
              id TEXT PRIMARY KEY,
              parcelle_id TEXT,
              requested_at TEXT NOT NULL,
              request_json TEXT NOT NULL,
              result_json TEXT NOT NULL,
              status TEXT NOT NULL,
              created_at TEXT NOT NULL
            )
          ''');
        }
      },
    );
  }

  // Enregistrer une parcelle
  Future<void> insertParcelle(Parcelle parcelle) async {
    final db = await database;

    await db.insert(
      'parcelles',
      parcelle.toMap(),
      conflictAlgorithm: ConflictAlgorithm.abort,
    );
  }

  // Récupérer les parcelles actives
  Future<List<Parcelle>> getParcelles() async {
    final db = await database;

    final results = await db.query(
      'parcelles',
      where: 'is_archived = ?',
      whereArgs: [0],
      orderBy: 'created_at DESC',
    );

    return results.map((map) => Parcelle.fromMap(map)).toList();
  }

  // Récupérer une parcelle par son identifiant
  Future<Parcelle?> getParcelleById(String id) async {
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

    return Parcelle.fromMap(results.first);
  }

  // Modifier une parcelle active
  Future<int> updateParcelle(Parcelle parcelle) async {
    final db = await database;

    final parcelleModifiee = parcelle.copyWith();

    return db.update(
      'parcelles',
      parcelleModifiee.toMap(),
      where: 'id = ? AND is_archived = ?',
      whereArgs: [parcelle.id, 0],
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

  Future<void> insertAnalysis({
    required String? parcelleId,
    required Map<String, dynamic> request,
    required Map<String, dynamic> result,
    required String status,
  }) async {
    final db = await database;
    final now = DateTime.now().toIso8601String();

    await db.insert(
      'analyses',
      {
        'id': const Uuid().v4(),
        'parcelle_id': parcelleId,
        'requested_at': now,
        'request_json': jsonEncode(request),
        'result_json': jsonEncode(result),
        'status': status,
        'created_at': now,
      },
      conflictAlgorithm: ConflictAlgorithm.abort,
    );
  }

  Future<List<Map<String, dynamic>>> getAnalyses() async {
    final db = await database;
    return db.query(
      'analyses',
      orderBy: 'created_at DESC',
    );
  }
}
