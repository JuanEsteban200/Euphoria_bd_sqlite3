from django import template

register = template.Library()

@register.filter
def mask_email(email):
    """
    Enmascara un email mostrando los 2 primeros caracteres del usuario
    y ocultando el resto con asteriscos; en el dominio muestra la primera
    letra del nombre del dominio y oculta el resto (manteniendo la extensión).

    Ejemplo:
      - ejemplo@gmail.com -> ej*****@g****.com
      - ab@dom.com -> ab@d**.com
    """
    try:
        if not email:
            return ''
        email = str(email).strip()
        if '@' not in email:
            return email

        user, domain = email.split('@', 1)
        user = user.strip()
        domain = domain.strip()

        # Enmascarar usuario: mostrar los 2 primeros caracteres
        if len(user) <= 2:
            masked_user = user[0] + ('*' if len(user) == 2 else '') if len(user) >= 1 else ''
        else:
            masked_user = user[:2] + '*' * (len(user) - 2)

        # Enmascarar dominio (antes del primer punto)
        if '.' in domain:
            domain_name, domain_rest = domain.split('.', 1)
            if len(domain_name) == 0:
                masked_domain = domain
            elif len(domain_name) == 1:
                masked_domain = '*' + '.' + domain_rest
            else:
                masked_domain = domain_name[0] + '*' * (len(domain_name) - 1) + '.' + domain_rest
        else:
            # dominio sin extensión
            if len(domain) <= 1:
                masked_domain = '*'
            else:
                masked_domain = domain[0] + '*' * (len(domain) - 1)

        return f"{masked_user}@{masked_domain}"
    except Exception:
        return email

