import 'dart:convert';

import 'package:uuid/uuid.dart';

import '../../../core/database/app_database.dart';

class SavedAgronomicAnalysis {
  final String id;
  final String parcelleId;
  final String analysisType;
  final String? cropId;
  final DateTime createdAt;
  final Map<String, dynamic> request;
  final Map<String, dynamic> response;

  const SavedAgronomicAnalysis({
    required this.id,
    required this.parcelleId,
    required this.analysisType,
    required this.cropId,
    required this.createdAt,
    required this.request,
    required this.response,
  });

  factory SavedAgronomicAnalysis.fromMap(Map<String, dynamic> map) {
    return SavedAgronomicAnalysis(
      id: map['id'] as String,
      parcelleId: map['parcelle_id'] as String,
      analysisType: map['analysis_type'] as String,
      cropId: map['crop_id'] as String?,
      createdAt: DateTime.parse(map['created_at'] as String),
      request: Map<String, dynamic>.from(
        jsonDecode(map['request_json'] as String) as Map,
      ),
      response: Map<String, dynamic>.from(
        jsonDecode(map['response_json'] as String) as Map,
      ),
    );
  }
}

class AgronomicAnalysisSummary {
  final String id;
  final String parcelleId;
  final String analysisType;
  final String? cropId;
  final DateTime createdAt;

  const AgronomicAnalysisSummary({
    required this.id,
    required this.parcelleId,
    required this.analysisType,
    required this.cropId,
    required this.createdAt,
  });

  factory AgronomicAnalysisSummary.fromMap(Map<String, dynamic> map) {
    return AgronomicAnalysisSummary(
      id: map['id'] as String,
      parcelleId: map['parcelle_id'] as String,
      analysisType: map['analysis_type'] as String,
      cropId: map['crop_id'] as String?,
      createdAt: DateTime.parse(map['created_at'] as String),
    );
  }
}

class AgronomicAnalysisStore {
  Future<SavedAgronomicAnalysis> save({
    required String parcelleId,
    required Map<String, dynamic> request,
    required Map<String, dynamic> response,
  }) async {
    final db = await AppDatabase.instance.database;
    final row = <String, dynamic>{
      'id': const Uuid().v4(),
      'parcelle_id': parcelleId,
      'analysis_type': response['analysis_type'] as String,
      'crop_id': request['crop_id'] as String?,
      'request_json': jsonEncode(request),
      'response_json': jsonEncode(response),
      'created_at': DateTime.now().toUtc().toIso8601String(),
    };
    await db.insert('agronomic_analyses', row);
    return SavedAgronomicAnalysis.fromMap(row);
  }

  Future<List<AgronomicAnalysisSummary>> listForParcelle(
    String parcelleId,
  ) async {
    final db = await AppDatabase.instance.database;
    final rows = await db.query(
      'agronomic_analyses',
      columns: ['id', 'parcelle_id', 'analysis_type', 'crop_id', 'created_at'],
      where: 'parcelle_id = ?',
      whereArgs: [parcelleId],
      orderBy: 'created_at DESC',
    );
    return rows.map(AgronomicAnalysisSummary.fromMap).toList();
  }

  Future<SavedAgronomicAnalysis?> getById({
    required String id,
    required String parcelleId,
  }) async {
    final db = await AppDatabase.instance.database;
    final rows = await db.query(
      'agronomic_analyses',
      where: 'id = ? AND parcelle_id = ?',
      whereArgs: [id, parcelleId],
      limit: 1,
    );
    if (rows.isEmpty) return null;
    return SavedAgronomicAnalysis.fromMap(rows.first);
  }
}
