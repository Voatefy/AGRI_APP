
import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../features/home/home_page.dart';
import '../../features/parcels/parcels_page.dart';
import '../../features/diagnosis/diagnosis_page.dart';
import '../../features/technical_sheets/technical_sheets_page.dart';
import '../../features/profile/profile_page.dart';

class MainNavigation extends StatefulWidget {
  const MainNavigation({super.key});

  @override
  State<MainNavigation> createState() => _MainNavigationState();
}

class _MainNavigationState extends State<MainNavigation> {
  int selectedIndex = 0;

  static const double barHeight = 112;
  static const double barTop = 28;
  static const double circleSize = 76;
  static const double horizontalInset = 12;

List<Widget> get pages => [
  HomePage(onNavigate: _onTabSelected),
  const ParcelsPage(),
  const DiagnosisPage(),
  const TechnicalSheetsPage(),
  const ProfilePage(),
];

void _onTabSelected(int index) {
  setState(() {
    selectedIndex = index;
  });
}

  final List<IconData> icons = const [
    Icons.home_rounded,
    Icons.landscape_rounded,
    Icons.document_scanner_rounded,
    Icons.menu_book_rounded,
    Icons.person_rounded,
  ];

  final List<String> labels = const [
    'Accueil',
    'Parcelles',
    'Diagnostic',
    'Fiches',
    'Profil',
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: IndexedStack(
          index: selectedIndex,
          children: pages,
        ),
      ),

      bottomNavigationBar: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(0, 0, 0, 8),
          child: SizedBox(
            height: barHeight,
            child: LayoutBuilder(
              builder: (context, constraints) {
                final itemWidth =
                    (constraints.maxWidth - horizontalInset * 2) / 5;

                final selectedCenter =
                    horizontalInset +
                    itemWidth * (selectedIndex + 0.5);

                return Stack(
                  clipBehavior: Clip.none,
                  children: [

                    // BARRE BLANCHE AVEC ENCOCHE
                    Positioned(
                      top: barTop,
                      left: 0,
                      right: 0,
                      bottom: 0,
                      child: Container(
                        decoration: BoxDecoration(
                          borderRadius: BorderRadius.circular(25),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.08),
                              blurRadius: 15,
                              offset: const Offset(0, 4),
                            ),
                          ],
                        ),
                        child: ClipPath(
                          clipper: NavigationBarClipper(
                            selectedCenter: selectedCenter,
                          ),
                          child: Container(
                            color: Colors.white,
                            padding: const EdgeInsets.symmetric(
                              horizontal: horizontalInset,
                            ),
                            child: Row(
                              children: List.generate(5, (index) {
                                final isSelected =
                                    selectedIndex == index;

                                return Expanded(
                                  child: GestureDetector(
                                    behavior: HitTestBehavior.opaque,
                                    onTap: () {
                                      setState(() {
                                        selectedIndex = index;
                                      });
                                    },
                                    child: Column(
                                      mainAxisAlignment:
                                          MainAxisAlignment.start,
                                      children: [
                                        if (isSelected) ...[
                                          const SizedBox(height: 48),
                                        ] else ...[
                                          const SizedBox(height: 17),

                                          Icon(
                                            icons[index],
                                            size: 26,
                                            color: Colors.grey.shade600,
                                          ),

                                          const SizedBox(height: 5),
                                        ],

                                        Text(
                                          labels[index],
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                          textAlign: TextAlign.center,
                                          style: TextStyle(
                                            fontSize: 12,
                                            fontWeight: isSelected
                                                ? FontWeight.bold
                                                : FontWeight.normal,
                                            color: isSelected
                                                ? Colors.black
                                                : Colors.grey.shade600,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                );
                              }),
                            ),
                          ),
                        ),
                      ),
                    ),

                    // INDICATEUR INFÉRIEUR
                    Positioned(
                      bottom: 10,
                      left: constraints.maxWidth * 0.31,
                      right: constraints.maxWidth * 0.31,
                      child: Container(
                        height: 5,
                        decoration: BoxDecoration(
                          color: Colors.grey.shade600,
                          borderRadius: BorderRadius.circular(10),
                        ),
                      ),
                    ),
                    
                    // CERCLE FLOTTANT ANIMÉ
                    AnimatedPositioned(
                      duration: const Duration(milliseconds: 350),
                      curve: Curves.easeInOutCubic,
                      top: 0,
                      left: selectedCenter - 58 / 2,
                      child: Container(
                        width: 58,
                        height: 58,
                        decoration: BoxDecoration(
                          color: Colors.white,
                          shape: BoxShape.circle,
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.10),
                              blurRadius: 10,
                              offset: const Offset(0, 3),
                            ),
                          ],
                        ),
                        child: Center(
                          child: AnimatedSwitcher(
                            duration: const Duration(milliseconds: 250),
                            child: Icon(
                              icons[selectedIndex],
                              key: ValueKey(selectedIndex),
                              size: 30,
                              color: AppTheme.primary.withValues(alpha: 0.65),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                );
              },
            ),
          ),
        ),
      ),
    );
  }
}

// ENCOCHE ARRONDIE
class NavigationBarClipper extends CustomClipper<Path> {
  final double selectedCenter;

  NavigationBarClipper({
    required this.selectedCenter,
  });

  @override
  Path getClip(Size size) {
    const radius = 25.0;
    const notchWidth = 48.0;
    const notchDepth = 43.0;

    final center = selectedCenter;
    final path = Path();

    path.moveTo(0, radius);

    path.quadraticBezierTo(0, 0, radius, 0);

    path.lineTo(center - notchWidth, 0);

    path.cubicTo(
      center - 35, 0,
      center - 37, notchDepth,
      center, notchDepth,
    );

    path.cubicTo(
      center + 37, notchDepth,
      center + 35, 0,
      center + notchWidth, 0,
    );

    path.lineTo(size.width - radius, 0);

    path.quadraticBezierTo(
      size.width, 0,
      size.width, radius,
    );

    path.lineTo(size.width, size.height - radius);

    path.quadraticBezierTo(
      size.width,
      size.height,
      size.width - radius,
      size.height,
    );

    path.lineTo(radius, size.height);

    path.quadraticBezierTo(
      0,
      size.height,
      0,
      size.height - radius,
    );

    path.close();

    return path;
  }

  @override
  bool shouldReclip(covariant NavigationBarClipper oldClipper) {
    return oldClipper.selectedCenter != selectedCenter;
  }
}
