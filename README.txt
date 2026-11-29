HexVade Input Engine 0.3.0 - Windows prototype
Run Setup.bat then Start.bat. Existing ViGEmBus driver required.
Optional Build-EXE.bat builds dist\HexVadeInput\HexVadeInput.exe; keep entire folder.
F8 toggles emulation. F9 cycles GTA foot/vehicle/flight. Disable before typing.
Forza: W/S triggers, A/D steering. Ramp 0 is immediate. Mouse smoothing 0 is fastest.
Unlimited mouse is optional cursor recentering on primary display, not Raw Input.
F8 releases capture. Tray menu Show / Exit. Report call metric measures only local report construction/submission, not end-to-end latency.
Profiles saved in LOCALAPPDATA\HexVadeInput. GTA VI mapping is provisional. Vehicle/flight presets are experimental.
Windows runtime and EXE build not tested. Keep 0.2 as fallback.

0.4.0: 27 game presets plus Custom. Automatic title detection checks once per second; generic cloud titles require manual selection. Switching disables emulation for safety; press F8. Automatic settings disable mouse for racing and enable center lock for other games. Presets are approximate PC-style mappings, not verified against official PC bindings or individual games. No guarantee of cloud catalog availability. Existing v03 profiles are not imported. Windows runtime not tested.

0.4.1 partial audit: GTA V character wheel and interaction menu button added (hold M for interaction menu); FH5 camera Tab, horn R3, photo and ANNA bindings updated. FH6 unchanged. Other presets remain approximate. FH5 clutch/handbrake and full game layouts require physical confirmation. GTA VI remains provisional. New settings file prevents old defaults overriding corrections; custom settings are not migrated. Sources: https://thegta.wiki/wiki/controls-for-gta-v/ and https://brgeeks.com/forza-horizon-5-controls-pc-xbox/ (the latter contains inconsistent trigger labels; existing RT accelerate/LT brake retained). No Windows test.

0.4.2: redesigned navigation, live mapped-action indicators, tuning and diagnostics. Existing profile storage retained. Windows runtime not tested.

0.4.3: Library with animated hover, searchable cards, cached Steam artwork where available. Play opens Xbox Cloud search in default browser; direct game URLs and embedded browser not implemented. Artwork and Xbox availability not verified.

0.4.4: Experimental WebView2 window (separate from launcher, persistent browser storage). Install Microsoft Edge WebView2 Runtime if missing. If sign-in, streaming, or controller detection fails, close that window and disable Built-in browser (beta), then launch externally. No cloud compatibility guarantee. Only Forza Horizon 5 has a verified built-in direct URL; other titles use search. Set a direct URL via Game profiles. No added profiles or artwork in this build. F8 still toggles the existing input engine. Browser window is not embedded in the main Tk window. 

0.4.6 Ultimate Update: favorites and favorites-only filter, profile JSON import/export, atomic settings writes, saved tuning and browser preference, maximized cloud window, prevent profile changes while emulation is active during automatic detection, prevent profile change when an existing internal cloud window blocks launch, neutral report attempt on driver failure. Existing profiles and artwork fetching retained. No new verified game mappings or bundled artwork. Windows runtime not tested.
