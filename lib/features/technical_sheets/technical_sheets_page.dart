
import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';

class TechnicalSheetsPage extends StatefulWidget {
  const TechnicalSheetsPage({super.key});

  @override
  State<TechnicalSheetsPage> createState() =>
      _TechnicalSheetsPageState();
}

class _TechnicalSheetsPageState extends State<TechnicalSheetsPage> {
  final TextEditingController searchController =
      TextEditingController();

  String selectedCategory = 'Toutes';

  final List<_SheetCategory> categories = const [
    _SheetCategory(
      name: 'Toutes',
      icon: Icons.grid_view_rounded,
    ),
    _SheetCategory(
      name: 'Cultures',
      icon: Icons.grass_rounded,
    ),
    _SheetCategory(
      name: 'Maladies',
      icon: Icons.biotech_rounded,
    ),
    _SheetCategory(
      name: 'Fertilisation',
      icon: Icons.compost_rounded,
    ),
    _SheetCategory(
      name: 'Irrigation',
      icon: Icons.water_drop_rounded,
    ),
    _SheetCategory(
      name: 'Pratiques',
      icon: Icons.agriculture_rounded,
    ),
  ];

  @override
  void dispose() {
    searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppTheme.background,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // EN-TÊTE
              const Text(
                'Fiches techniques',
                style: TextStyle(
                  fontSize: 25,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 7),
              const Text(
                'Apprenez les bonnes pratiques pour mieux '
                'entretenir vos cultures.',
                style: TextStyle(
                  fontSize: 13,
                  height: 1.5,
                  color: AppTheme.textSecondary,
                ),
              ),

              const SizedBox(height: 24),

              // RECHERCHE
              TextField(
                controller: searchController,
                onChanged: (_) => setState(() {}),
                decoration: InputDecoration(
                  hintText: 'Rechercher une fiche...',
                  prefixIcon: const Icon(Icons.search_rounded),
                  suffixIcon: searchController.text.isNotEmpty
                      ? IconButton(
                          onPressed: () {
                            searchController.clear();
                            setState(() {});
                          },
                          icon: const Icon(Icons.close_rounded),
                        )
                      : null,
                  filled: true,
                  fillColor: Colors.white,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(15),
                    borderSide: BorderSide.none,
                  ),
                ),
              ),

              const SizedBox(height: 26),

              // CATÉGORIES
              const Text(
                'Catégories',
                style: TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 14),

              Wrap(
                spacing: 9,
                runSpacing: 10,
                children: categories.map((category) {
                  final selected =
                      selectedCategory == category.name;

                  return ChoiceChip(
                    avatar: Icon(
                      category.icon,
                      size: 17,
                      color: selected
                          ? Colors.white
                          : AppTheme.primary,
                    ),
                    label: Text(category.name),
                    selected: selected,
                    onSelected: (_) {
                      setState(() {
                        selectedCategory = category.name;
                      });
                    },
                    selectedColor: AppTheme.primary,
                    backgroundColor: Colors.white,
                    labelStyle: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                      color: selected
                          ? Colors.white
                          : AppTheme.textPrimary,
                    ),
                    side: BorderSide.none,
                    showCheckmark: false,
                  );
                }).toList(),
              ),

              const SizedBox(height: 28),

              // SECTION FICHES
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Bibliothèque agricole',
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  Icon(
                    Icons.menu_book_rounded,
                    color: AppTheme.primary,
                  ),
                ],
              ),

              const SizedBox(height: 14),

              // ÉTAT VIDE
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(25),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Column(
                  children: [
                    Container(
                      width: 80,
                      height: 80,
                      decoration: BoxDecoration(
                        color: AppTheme.primary.withValues(
                          alpha: 0.09,
                        ),
                        shape: BoxShape.circle,
                      ),
                      child: const Icon(
                        Icons.menu_book_rounded,
                        size: 38,
                        color: AppTheme.primary,
                      ),
                    ),
                    const SizedBox(height: 18),
                    Text(
                      searchController.text.isNotEmpty
                          ? 'Aucune fiche trouvée'
                          : 'Votre bibliothèque est vide',
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 9),
                    Text(
                      searchController.text.isNotEmpty
                          ? 'Aucune fiche ne correspond à votre recherche.'
                          : 'Les fiches techniques agricoles '
                              'seront disponibles ici. '
                              'Vous pourrez les consulter même hors ligne '
                              'après leur téléchargement.',
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        fontSize: 13,
                        height: 1.6,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 20),

              // MODE HORS LIGNE
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: const Color(0xFFEAF3E9),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: const Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(
                      Icons.offline_pin_rounded,
                      color: AppTheme.primary,
                      size: 24,
                    ),
                    SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Consultation hors ligne',
                            style: TextStyle(
                              fontWeight: FontWeight.bold,
                              color: AppTheme.primary,
                            ),
                          ),
                          SizedBox(height: 5),
                          Text(
                            'Les fiches téléchargées resteront '
                            'accessibles sans connexion Internet.',
                            style: TextStyle(
                              fontSize: 12,
                              height: 1.5,
                              color: AppTheme.textPrimary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SheetCategory {
  final String name;
  final IconData icon;

  const _SheetCategory({
    required this.name,
    required this.icon,
  });
}
