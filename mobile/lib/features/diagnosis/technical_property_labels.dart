const technicalPropertyLabels = <String, String>{
  'altitude': 'Altitude',
  'annual_rainfall': 'Précipitations annuelles',
  'bulk_density': 'Densité apparente',
  'dry_spell_exposure': 'Exposition aux séquences sèches',
  'effective_cation_exchange_capacity':
      'Capacité d’échange cationique effective',
  'effective_soil_depth': 'Profondeur utile du sol',
  'electrical_conductivity_saturation_extract':
      'Conductivité électrique de l’extrait de pâte saturée',
  'extractable_aluminium': 'Aluminium extractible',
  'extractable_calcium': 'Calcium extractible',
  'extractable_iron': 'Fer extractible',
  'extractable_magnesium': 'Magnésium extractible',
  'extractable_phosphorus': 'Phosphore assimilable',
  'extractable_potassium': 'Potassium extractible',
  'extractable_sulphur': 'Soufre extractible',
  'extractable_zinc': 'Zinc extractible',
  'flooded_soil_ph': 'pH du sol inondé',
  'flooding_risk': 'Risque d’inondation',
  'growing_season_rainfall': 'Précipitations de la saison culturale',
  'irrigation_water_availability': 'Disponibilité de l’eau d’irrigation',
  'irrigation_water_control': 'Maîtrise de l’eau d’irrigation',
  'irrigation_water_source': 'Source d’eau d’irrigation',
  'mean_temperature': 'Température moyenne',
  'organic_carbon': 'Carbone organique',
  'rainfall_regime': 'Régime des précipitations',
  'seasonal_water_availability': 'Disponibilité saisonnière de l’eau',
  'slope_angle': 'Pente du terrain',
  'soil': 'Sol',
  'soil_drainage_class': 'Classe de drainage du sol',
  'soil_ph': 'pH du sol',
  'stone_content': 'Teneur en éléments grossiers',
  'terrain': 'Terrain',
  'texture_class': 'Texture du sol',
  'total_nitrogen': 'Azote total',
  'water': 'Eau',
};

String technicalPropertyLabel(String identifier) {
  return technicalPropertyLabels[identifier] ?? identifier.replaceAll('_', ' ');
}
