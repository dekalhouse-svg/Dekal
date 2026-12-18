import os
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
class Command(BaseCommand):
 def handle(self,*args,**kwargs):
  username=os.environ.get("FOUNDER_USERNAME","").strip(); password=os.environ.get("FOUNDER_PASSWORD","")
  if not username or not password: self.stdout.write("Founder credentials not configured."); return
  User=get_user_model(); user,created=User.objects.get_or_create(username=username,defaults={"is_staff":True,"is_superuser":True})
  if created or not user.check_password(password):
   user.is_staff=True; user.is_superuser=True; user.set_password(password); user.save()
  self.stdout.write(self.style.SUCCESS("Founder account ready."))
