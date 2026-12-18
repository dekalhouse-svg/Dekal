import json
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import Platform, DailyMetric

def founder(user): return user.is_authenticated and user.is_superuser
def login_view(request):
 if request.user.is_authenticated: return redirect("dashboard")
 error=""
 if request.method=="POST":
  user=authenticate(request,username=request.POST.get("username","").strip(),password=request.POST.get("password",""))
  if user and user.is_superuser: login(request,user); return redirect("dashboard")
  error="Identifiants incorrects ou accès non autorisé."
 return render(request,"login.html",{"error":error})
@login_required
def logout_view(request):
 logout(request); return redirect("login")
@login_required
@user_passes_test(founder)
def dashboard(request):
 today=timezone.localdate(); period=request.GET.get("period","30")
 if period not in {"7","30","90","365"}: period="30"
 days=int(period); start=today-timedelta(days=days-1); prev=start-timedelta(days=days)
 current=DailyMetric.objects.filter(day__gte=start,day__lte=today); previous=DailyMetric.objects.filter(day__gte=prev,day__lt=start)
 def aggregate(q): return q.aggregate(visitors=Sum("visitors"),unique=Sum("unique_visitors"),users=Sum("registered_users"),active=Sum("active_users"),projects=Sum("projects"),developers=Sum("developers"),reviews=Sum("reviews"))
 a,b=aggregate(current),aggregate(previous); stats={}
 for k in ["visitors","unique","users","active","projects","developers","reviews"]:
  v=a[k] or 0; old=b[k] or 0
  stats[k]={"value":v,"change":round((v-old)*100/old,1) if old else None}
 labels=[]; series=[]
 for i in range(days):
  d=start+timedelta(days=i); labels.append(d.strftime("%d/%m"))
  row=current.filter(day=d).aggregate(v=Sum("visitors"),u=Sum("registered_users"))
  series.append({"visitors":row["v"] or 0,"users":row["u"] or 0})
 platforms=Platform.objects.all()
 return render(request,"dashboard.html",{"stats":stats,"platforms":platforms,"period":period,"labels":json.dumps(labels),"series":json.dumps(series),"has_metrics":current.exists(),"connected":platforms.filter(is_connected=True).count(),"total":platforms.count()})
@csrf_exempt
def ingest_metrics(request):
 if request.method!="POST": return JsonResponse({"error":"method_not_allowed"},status=405)
 token=request.headers.get("X-Dekal-Token","")
 if not settings.DEKAL_INGEST_TOKEN or token!=settings.DEKAL_INGEST_TOKEN: return JsonResponse({"error":"unauthorized"},status=401)
 try:
  data=json.loads(request.body or "{}"); p=Platform.objects.get(slug=str(data["platform"]).strip()); vals={}
  for key in ["visitors","unique_visitors","registered_users","active_users","projects","developers","reviews"]:
   vals[key]=int(data.get(key,0))
   if vals[key]<0: raise ValueError()
  DailyMetric.objects.update_or_create(platform=p,day=timezone.localdate(),defaults=vals)
  p.is_connected=True; p.save(update_fields=["is_connected"])
  return JsonResponse({"ok":True,"platform":p.slug})
 except Platform.DoesNotExist: return JsonResponse({"error":"unknown_platform"},status=404)
 except (ValueError,TypeError,KeyError,json.JSONDecodeError): return JsonResponse({"error":"invalid_payload"},status=400)
