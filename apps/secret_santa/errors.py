class SecretSantaError(Exception):
    pass

class InvalidJoinCodeError(SecretSantaError):
    pass


class SignupClosedError(SecretSantaError):
    pass


class NameTakenError(SecretSantaError):
    pass


class LockedOutError(SecretSantaError):
    pass


class InvalidCredentialError(SecretSantaError):
    pass


class ParticipantNotFoundError(SecretSantaError):
    pass


class AlreadyDrawnError(SecretSantaError):
    pass


class NotEnoughParticipantsError(SecretSantaError):
    pass