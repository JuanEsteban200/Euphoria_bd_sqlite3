from django.urls import path
from login.views import login_view, LogoutredirectView

app_name = 'login'

urlpatterns = [
    path('', login_view.as_view(), name="login"),
    path('login/', login_view.as_view(), name="login_alt"),
    path('logout/', LogoutredirectView.as_view(), name="logout"),
]
