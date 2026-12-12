
import 'package:uuid/uuid.dart';

class Parcelle {
  final String id;
  final String nom;
  final double latitude;
  final double longitude;
  final double? superficieHa;
  final String? localite;
  final bool isArchived;
  final DateTime createdAt;
  final DateTime updatedAt;

  const Parcelle({
    required this.id,
    required this.nom,
    required this.latitude,
    required this.longitude,
    this.superficieHa,
    this.localite,
    this.isArchived = false,
    required this.createdAt,
    required this.updatedAt,
  });

  // Créer une nouvelle parcelle avec un identifiant UUID
  factory Parcelle.nouvelle({
    required String nom,
    required double latitude,
    required double longitude,
    double? superficieHa,
    String? localite,
  }) {
    final maintenant = DateTime.now();

    return Parcelle(
      id: const Uuid().v4(),
      nom: nom,
      latitude: latitude,
      longitude: longitude,
      superficieHa: superficieHa,
      localite: localite,
      createdAt: maintenant,
      updatedAt: maintenant,
    );
  }

  // Convertir les données SQLite en objet Parcelle
  factory Parcelle.fromMap(Map<String, dynamic> map) {
    return Parcelle(
      id: map['id'] as String,
      nom: map['nom'] as String,
      latitude: (map['latitude'] as num).toDouble(),
      longitude: (map['longitude'] as num).toDouble(),
      superficieHa: (map['superficie_ha'] as num?)?.toDouble(),
      localite: map['localite'] as String?,
      isArchived: (map['is_archived'] as int) == 1,
      createdAt: DateTime.parse(map['created_at'] as String),
      updatedAt: DateTime.parse(map['updated_at'] as String),
    );
  }

  // Convertir l'objet Parcelle en données SQLite
  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'nom': nom,
      'latitude': latitude,
      'longitude': longitude,
      'superficie_ha': superficieHa,
      'localite': localite,
      'is_archived': isArchived ? 1 : 0,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
    };
  }

  // Créer une copie avec certaines valeurs modifiées
  Parcelle copyWith({
    String? nom,
    double? latitude,
    double? longitude,
    double? superficieHa,
    String? localite,
    bool? isArchived,
  }) {
    return Parcelle(
      id: id,
      nom: nom ?? this.nom,
      latitude: latitude ?? this.latitude,
      longitude: longitude ?? this.longitude,
      superficieHa: superficieHa ?? this.superficieHa,
      localite: localite ?? this.localite,
      isArchived: isArchived ?? this.isArchived,
      createdAt: createdAt,
      updatedAt: DateTime.now(),
    );
  }
}
