from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

# Create your models here.

class MyAccountManager(BaseUserManager):
    def create_user(self, first_name, last_name, username, email, password=None):
        if not email:
            raise ValueError('User must have an email address')
        
        if not username:
             raise ValueError('User must have username')
        
        user = self.model(
            email = self.normalize_email(email),
            username = username, 
            first_name = first_name,
            last_name = last_name,
        )

        user.set_password(password)
        user.save(using=self._db)
        return user
    

    def create_superuser(self,first_name, last_name, username, email, password):
        user = self.create_user(
            email = self.normalize_email(email),
            username=username,
            first_name=first_name,
            last_name=last_name,
            password=password,
        )
        user.is_admin = True
        user.is_active = True
        user.is_staff = True
        user.is_superadmin = True
        user.save(using=self._db)
        return user






class Account(AbstractBaseUser):
    first_name   = models.CharField(max_length=50)
    last_name    = models.CharField(max_length=50)
    username     = models.CharField(max_length=50, unique=True)
    email        = models.EmailField(max_length=100, unique=True)
    phone_number = models.CharField(max_length=50)


    date_joined  = models.DateTimeField(auto_now_add=True)
    last_login   = models.DateTimeField(auto_now_add=True)
    is_admin     = models.BooleanField(default=False)
    is_staff     = models.BooleanField(default=False)
    is_active     = models.BooleanField(default=False)
    is_superadmin     = models.BooleanField(default=False)


    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    objects = MyAccountManager()


    def __str__(self):
        return self.email
    
    def has_perm(self, perm, obj=None):
        return self.is_admin
    
    def has_module_perms(self, app_label):
        return True


class UserProfile(models.Model):
    user = models.OneToOneField(Account, on_delete=models.CASCADE)
    address_line_1 = models.CharField(blank=True, max_length=100)
    address_line_2 = models.CharField(blank=True, max_length=100)
  
    profile_picture = models.ImageField(blank=True, upload_to="userprofile/")
    nid_picture = models.ImageField(blank=True, upload_to="nidpicture/")
    nid_number = models.CharField(blank=True, max_length=100)
    dob = models.DateTimeField(null=True, blank=True)
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    gender = models.CharField(null=True, blank=True, choices=GENDER_CHOICES, max_length=10)


    nomine_name = models.CharField(blank=True, max_length=50)
    nomine_relation = models.CharField(blank=True, max_length=50)
    nomine_phone = models.CharField(blank=True, max_length=50)
    nomine_nid_picture = models.ImageField(blank=True, upload_to="nomine_nidpicture/")
    nomine_nid_number = models.CharField(blank=True, max_length=100)


# Analytics Models
class InvestmentAnalytics(models.Model):
    """Aggregate analytics data for each user"""
    user = models.OneToOneField(Account, on_delete=models.CASCADE, related_name='analytics')
    
    # Portfolio Stats
    total_invested = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_portfolio_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_returns = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Investment Count
    active_investments = models.IntegerField(default=0)
    total_investments = models.IntegerField(default=0)
    completed_investments = models.IntegerField(default=0)
    
    # ROI Stats
    average_roi = models.FloatField(default=0)
    highest_roi = models.FloatField(default=0)
    lowest_roi = models.FloatField(default=0)
    
    # Dates
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Analytics - {self.user.email}"
    
    def recalculate(self):
        """Recalculate all analytics based on current investments"""
        from funds.models import Investment
        
        investments = self.user.investments.all()
        
        self.total_invested = sum(float(inv.amount) for inv in investments)
        self.total_portfolio_value = sum(float(inv.current_value) for inv in investments)
        self.total_returns = sum(float(inv.returns_earned) for inv in investments)
        
        active = investments.filter(status='active')
        self.active_investments = active.count()
        self.total_investments = investments.count()
        self.completed_investments = investments.filter(status='completed').count()
        
        rois = [inv.roi_percentage for inv in investments if inv.amount > 0]
        if rois:
            self.average_roi = sum(rois) / len(rois)
            self.highest_roi = max(rois)
            self.lowest_roi = min(rois)
        
        self.save()





    def __str__(self):
        return self.user.first_name
    
    def full_address(self):
        return f"(self.address_line1) (self.address_line_2)"






