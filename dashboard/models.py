from django.db import models
from django.utils import timezone
class Platform(models.Model):
 name=models.CharField(max_length=100,unique=True); slug=models.SlugField(max_length=100,unique=True)
 public_url=models.URLField(blank=True); admin_url=models.URLField(blank=True); is_connected=models.BooleanField(default=False)
 def __str__(self): return self.name
 class Meta: ordering=["name"]
class DailyMetric(models.Model):
 platform=models.ForeignKey(Platform,on_delete=models.CASCADE,related_name="metrics"); day=models.DateField(default=timezone.localdate)
 visitors=models.PositiveIntegerField(default=0); unique_visitors=models.PositiveIntegerField(default=0); registered_users=models.PositiveIntegerField(default=0); active_users=models.PositiveIntegerField(default=0); projects=models.PositiveIntegerField(default=0); developers=models.PositiveIntegerField(default=0); reviews=models.PositiveIntegerField(default=0)
 class Meta:
  constraints=[models.UniqueConstraint(fields=["platform","day"],name="unique_platform_metric_day")]
