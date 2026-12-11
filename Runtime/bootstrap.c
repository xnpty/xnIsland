extern void XNInstallLanguageMenu(void);

__attribute__((constructor)) static void install_xnisland_features(void) {
    XNInstallLanguageMenu();
}
