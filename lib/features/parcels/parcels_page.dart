
import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../core/database/app_database.dart';
import 'models/parcelle.dart';
import 'create_parcel_page.dart';
import 'parcel_detail_page.dart';

class ParcelsPage extends StatefulWidget {
  const ParcelsPage({super.key});

  @override
  State<ParcelsPage> createState() => _ParcelsPageState();
}

class _ParcelsPageState extends State<ParcelsPage> {
  List<Parcelle> parcelles = [];
  bool isLoading = true;
  String searchQuery = '';

  @override
  void initState() {
    super.initState();
    _loadParcelles();
  }

  Future<void> _loadParcelles() async {
    try {
      final result = await AppDatabase.instance.getParcelles();

      if (!mounted) return;

      setState(() {
        parcelles = result;
        isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        isLoading = false;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Impossible de charger les parcelles.'),
        ),
      );
    }
  }

  Future<void> _openCreateForm() async {
    final result = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (context) => const CreateParcelPage(),
      ),
    );

    if (result == true) {
      await _loadParcelles();
    }
  }

  Future<void> _openParcelDetail(Parcelle parcelle) async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => ParcelDetailPage(
          parcelle: parcelle,
        ),
      ),
    );
  }

  List<Parcelle> get filteredParcelles {
    if (searchQuery.trim().isEmpty) {
      return parcelles;
    }

    return parcelles.where((parcelle) {
      return parcelle.nom.toLowerCase().contains(
        searchQuery.trim().toLowerCase(),
      );
    }).toList();
  }

  @override
  Widget build(BuildContext context) {
    final displayedParcelles = filteredParcelles;

    return Scaffold(
      backgroundColor: AppTheme.background,
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _openCreateForm,
        backgroundColor: AppTheme.primary,
        foregroundColor: Colors.white,
        icon: const Icon(Icons.add),
        label: const Text('Ajouter une parcelle'),
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 20, 20, 0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Mes parcelles',
                style: TextStyle(
                  fontSize: 26,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'Gérez vos terrains et suivez vos cultures.',
                style: TextStyle(
                  fontSize: 13,
                  color: AppTheme.textSecondary,
                ),
              ),
              const SizedBox(height: 24),

              TextField(
                onChanged: (value) {
                  setState(() {
                    searchQuery = value;
                  });
                },
                decoration: InputDecoration(
                  hintText: 'Rechercher une parcelle...',
                  prefixIcon: const Icon(Icons.search_rounded),
                  filled: true,
                  fillColor: Colors.white,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(15),
                    borderSide: BorderSide.none,
                  ),
                  contentPadding: const EdgeInsets.symmetric(
                    vertical: 15,
                  ),
                ),
              ),

              const SizedBox(height: 20),

              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  const Text(
                    'Toutes les parcelles',
                    style: TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.bold,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      '${parcelles.length} parcelle(s)',
                      style: const TextStyle(
                        fontSize: 12,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 16),

              Expanded(
                child: _buildContent(displayedParcelles),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildContent(List<Parcelle> displayedParcelles) {
    if (isLoading) {
      return const Center(
        child: CircularProgressIndicator(
          color: AppTheme.primary,
        ),
      );
    }

    if (displayedParcelles.isEmpty) {
      return _buildEmptyState();
    }

    return RefreshIndicator(
      color: AppTheme.primary,
      onRefresh: _loadParcelles,
      child: ListView.separated(
        padding: const EdgeInsets.only(bottom: 24),
        itemCount: displayedParcelles.length,
        separatorBuilder: (_, _) => const SizedBox(height: 12),
        itemBuilder: (context, index) {
          final parcelle = displayedParcelles[index];
          return _buildParcelleCard(parcelle);
        },
      ),
    );
  }

  Widget _buildEmptyState() {
    final isSearching = searchQuery.trim().isNotEmpty;

    return Center(
      child: SingleChildScrollView(
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.all(24),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(22),
          ),
          child: Column(
            children: [
              Container(
                width: 90,
                height: 90,
                decoration: BoxDecoration(
                  color: AppTheme.primary.withValues(alpha: 0.09),
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.landscape_rounded,
                  size: 45,
                  color: AppTheme.primary,
                ),
              ),
              const SizedBox(height: 20),
              Text(
                isSearching
                    ? 'Aucun résultat trouvé'
                    : 'Aucune parcelle enregistrée',
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: AppTheme.textPrimary,
                ),
              ),
              const SizedBox(height: 10),
              Text(
                isSearching
                    ? 'Aucune parcelle ne correspond à votre recherche.'
                    : 'Vos parcelles apparaîtront ici après '
                        'leur enregistrement. Vous pourrez ensuite '
                        'consulter leurs informations, analyses '
                        'et campagnes agricoles.',
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 13,
                  height: 1.6,
                  color: AppTheme.textSecondary,
                ),
              ),
              if (!isSearching) ...[
                const SizedBox(height: 20),
                const Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(
                      Icons.gps_fixed_rounded,
                      size: 17,
                      color: AppTheme.primary,
                    ),
                    SizedBox(width: 7),
                    Text(
                      'Localisation GPS requise',
                      style: TextStyle(
                        fontSize: 12,
                        color: AppTheme.primary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildParcelleCard(Parcelle parcelle) {
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(18),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () => _openParcelDetail(parcelle),
        child: Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(18),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(
                    Icons.landscape_rounded,
                    color: AppTheme.primary,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      parcelle.nom,
                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                  ),
                  const Icon(
                    Icons.chevron_right_rounded,
                    color: AppTheme.textSecondary,
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Text(
                'GPS : ${parcelle.latitude}, ${parcelle.longitude}',
                style: const TextStyle(
                  fontSize: 12,
                  color: AppTheme.textSecondary,
                ),
              ),
              if (parcelle.superficieHa != null) ...[
                const SizedBox(height: 6),
                Text(
                  'Superficie : ${parcelle.superficieHa} ha',
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ],
              if (parcelle.localite != null &&
                  parcelle.localite!.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(
                  'Localité : ${parcelle.localite}',
                  style: const TextStyle(
                    fontSize: 12,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
