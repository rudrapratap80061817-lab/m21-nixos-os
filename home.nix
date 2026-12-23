{ config, pkgs, pkgs-unstable, lib, ... }:
{
  home.username = "rudra";
  home.homeDirectory = "/home/rudra";
  home.stateVersion = "24.05";

  programs.zsh = {
    enable = true;
    enableCompletion = true;
    autosuggestion.enable = true;
    syntaxHighlighting.enable = true;
    shellAliases = {
      ll = "eza -la --icons";
      cat = "bat";
      rebuild = "nh os switch /etc/nixos";
      rollback = "sudo nixos-rebuild switch --rollback";
      clean = "nh clean all --keep 3";
    };
  };

  programs.starship.enable = true;
  programs.zoxide = { enable = true; enableZshIntegration = true; };
  programs.fzf = { enable = true; enableZshIntegration = true; };
  programs.direnv = { enable = true; nix-direnv.enable = true; };

  home.activation.m21PlasmaDefaults = lib.hm.dag.entryAfter [ "writeBoundary" ] ''
    mkdir -p "$HOME/.config"
    if [ ! -f "$HOME/.config/.m21-plasma-init" ]; then
      cat > "$HOME/.config/kdeglobals" << 'KDEEOF'
[General]
ColorScheme=BreezeDark
Name=Breeze Dark
[Icons]
Theme=breeze-dark
KDEEOF
      cat > "$HOME/.config/kwinrc" << 'KWINEOF'
[Plugins]
wobblywindowsEnabled=true
slideEnabled=true
magiclampEnabled=true
[TabBox]
LayoutName=thumbnail_grid
KWINEOF
      touch "$HOME/.config/.m21-plasma-init"
    fi
  '';
}
