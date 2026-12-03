class ServiceError(Exception):
    pass


def explain_error(error):
    status_code = getattr(error, "status_code", None)
    error_name = type(error).__name__
    if status_code == 401:
        return "The API key was refused. Check GROQ_API_KEY and ELEVENLABS_API_KEY in your .env file."
    if status_code == 429:
        return "Too many requests: the free quota is used up for now. Wait a minute and try again."
    if status_code == 413:
        return "This file is too large for the provider. Try a smaller one."
    if status_code in (400, 422):
        return "The provider refused this request (for example an image or audio file it cannot read). Try another file."
    if "Timeout" in error_name:
        return "The provider took too long to answer. Please try again."
    if "Connection" in error_name:
        return "Cannot reach the provider. Check your internet connection."
    return "Something went wrong with the provider. Please try again."
