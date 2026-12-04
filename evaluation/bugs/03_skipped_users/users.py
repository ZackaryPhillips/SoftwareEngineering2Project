def remove_inactive(users):
    """Remove users who are not active from the list, and return the list."""
    for user in users:
        if not user["active"]:
            users.remove(user)
    return users
