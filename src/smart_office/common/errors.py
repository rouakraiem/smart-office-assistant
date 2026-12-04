"""Exceptions metier avec messages exploitables par l'utilisateur."""


class SmartOfficeError(Exception):
    """Classe de base."""


class VideoSourceError(SmartOfficeError):
    """Video invalide, introuvable ou illisible."""


class WebcamUnavailableError(VideoSourceError):
    """Webcam absente ou occupee."""


class ModelNotFoundError(SmartOfficeError):
    """Modele IA ou dependance manquant(e)."""


class ConfigError(SmartOfficeError):
    """Fichier de configuration invalide."""
