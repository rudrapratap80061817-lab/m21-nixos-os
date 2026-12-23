{ config, pkgs, pkgs-unstable, lib, ... }:
let
  m21Py = pkgs.python3.withPackages (ps: [ ps.pygobject3 ps.pycairo ]);
  m21Kb = pkgs.writeShellScriptBin "m21-kb" ''
    export GTK_THEME="Breeze-Dark"
    export GI_TYPELIB_PATH="${pkgs.gtk3}/lib/girepository-1.0:${pkgs.pango.out}/lib/girepository-1.0:${pkgs.gdk-pixbuf}/lib/girepository-1.0:${pkgs.atk}/lib/girepository-1.0:${pkgs.harfbuzz}/lib/girepository-1.0:${pkgs.gobject-introspection}/lib/girepository-1.0"
    exec ${m21Py}/bin/python3 /usr/local/bin/m21-kb.py "$@"
  '';
in {
  system.stateVersion = "24.05";
  networking.hostName = "SM-M215F";
  time.timeZone = "Asia/Kolkata";

  boot.loader.grub.enable = false;
  boot.loader.generic-extlinux-compatible.enable = false;
  fileSystems."/" = {
    device = "/dev/disk/by-label/NIXOS_M21";
    fsType = "ext4";
    options = [ "noatime" "nodiratime" "errors=remount-ro" ];
  };

  system.activationScripts.haliumInit = ''
    mkdir -p /sbin
    ln -sfn /nix/var/nix/profiles/system/init /sbin/init
  '';

  nix.settings = {
    experimental-features = [ "nix-command" "flakes" ];
    auto-optimise-store = true;
    max-jobs = 2;
    substituters = [ "https://cache.nixos.org" "https://nix-community.cachix.org" ];
    trusted-public-keys = [
      "cache.nixos.org-1:6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY="
      "nix-community.cachix.org-1:mB9FSh9qf2dCimDSUo8Zy7bkq5CX+/rkCWyvRCYg3Fs="
    ];
  };
  nixpkgs.config.allowUnfree = true;
  documentation.enable = false;
  documentation.nixos.enable = false;

  programs.nix-index-database.comma.enable = true;
  programs.nix-ld.enable = true;
  services.envfs.enable = true;
  programs.zsh.enable = true;
  programs.kdeconnect.enable = true;

  networking.networkmanager.enable = true;
  hardware.bluetooth.enable = true;
  hardware.opengl.enable = true;
  services.pipewire = { enable = true; alsa.enable = true; pulse.enable = true; };
  services.openssh.enable = true;

  zramSwap = { enable = true; algorithm = "lz4"; memoryPercent = 85; priority = 100; };
  swapDevices = [{ device = "/swapfile"; size = 2048; priority = 10; }];
  services.earlyoom.enable = true;

  services.xserver = {
    enable = true;
    videoDrivers = [ "fbdev" ];
    extraConfig = builtins.readFile ./assets/99-m21-landscape.conf;
  };
  services.displayManager.sddm.enable = true;
  services.displayManager.defaultSession = "plasmax11";
  services.displayManager.autoLogin = { enable = true; user = "rudra"; };
  services.desktopManager.plasma6.enable = true;

  environment.sessionVariables = {
    LIBGL_ALWAYS_SOFTWARE = "1";
    NH_FLAKE = "/etc/nixos";
  };

  systemd.services.m21-http-timesync = {
    description = "M21 HTTP Clock Sync";
    after = [ "network-online.target" ];
    wants = [ "network-online.target" ];
    wantedBy = [ "multi-user.target" ];
    serviceConfig = { Type = "oneshot"; RemainAfterExit = true; };
    script = ''
      D=$(${pkgs.curl}/bin/curl -sI --max-time 8 http://google.com | ${pkgs.gnugrep}/bin/grep -i "^Date:" | cut -d' ' -f2-)
      [ -n "$D" ] && ${pkgs.coreutils}/bin/date -s "$D" || true
    '';
  };

  fonts.packages = with pkgs; [ noto-fonts noto-fonts-emoji liberation_ttf carlito caladea ];

  users.users.rudra = {
    isNormalUser = true;
    initialPassword = "1234";
    shell = pkgs.zsh;
    extraGroups = [ "wheel" "networkmanager" "video" "input" "audio" "bluetooth" ];
  };
  security.sudo.wheelNeedsPassword = false;

  environment.systemPackages = (with pkgs; [
    m21Kb git curl wget tmux xdotool wmctrl xorg.xinput xorg.xrandr
    libreoffice-qt hunspell kdePackages.discover kdePackages.konsole kdePackages.dolphin
    breeze-gtk
  ]) ++ (with pkgs-unstable; [
    chromium nh nix-output-monitor nvd btop ripgrep fd bat eza fzf zoxide starship fastfetch
  ]);
}
