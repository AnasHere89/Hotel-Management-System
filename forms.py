from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import *


class UserRegistrationForm(forms.ModelForm):
    """Form for customer registration"""
    password1 = forms.CharField(
        label='Password', 
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password'
        })
    )
    password2 = forms.CharField(
        label='Confirm Password', 
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm password'
        })
    )
    phone = forms.CharField(
        max_length=20, 
        required=True, 
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '03001234567'
        })
    )
    cnic = forms.CharField(
        max_length=25, 
        required=True, 
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '35202-1234567-8'
        })
    )
    address = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 3,
            'placeholder': 'Enter your full address'
        }), 
        required=True
    )
    
    class Meta:
        model = User
        fields = ['username', 'email']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Choose a username'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'your@email.com'
            }),
        }
    
    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match")
        return password2
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        user.role = 'customer'
        if commit:
            user.save()
            Customer.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                cnic=self.cleaned_data['cnic'],
                address=self.cleaned_data['address']
            )
        return user


class EmployeeRegistrationForm(forms.ModelForm):
    """Form for adding new employees (Admin only)"""
    password1 = forms.CharField(
        label='Password', 
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    password2 = forms.CharField(
        label='Confirm Password', 
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    phone = forms.CharField(
        max_length=20, 
        required=True, 
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '03001234567'
        })
    )
    cnic = forms.CharField(
        max_length=25, 
        required=True, 
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '35202-1234567-8'
        })
    )
    designation = forms.CharField(
        max_length=50, 
        required=True, 
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., Receptionist, Manager'
        })
    )
    salary = forms.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        required=True, 
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '45000.00'
        })
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Username'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'employee@hotel.com'
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'First Name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Last Name'
            }),
        }
    
    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Passwords don't match")
        return password2
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        user.role = 'employee'
        user.is_staff = True
        if commit:
            user.save()
            Employee.objects.create(
                user=user,
                phone=self.cleaned_data['phone'],
                cnic=self.cleaned_data['cnic'],
                designation=self.cleaned_data['designation'],
                salary=self.cleaned_data['salary']
            )
        return user


class EmployeeUpdateForm(forms.ModelForm):
    """Form for updating existing employees"""
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        required=True
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'}),
        required=False
    )
    first_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        required=False
    )
    last_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        required=False
    )
    phone = forms.CharField(
        max_length=20, 
        required=True, 
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    cnic = forms.CharField(
        max_length=25, 
        required=True, 
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    designation = forms.CharField(
        max_length=50, 
        required=True, 
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    salary = forms.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        required=True, 
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = Employee
        fields = ['phone', 'cnic', 'designation', 'salary']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['username'].initial = self.instance.user.username
            self.fields['email'].initial = self.instance.user.email
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
    
    def save(self, commit=True):
        employee = super().save(commit=False)
        if commit:
            # Update user fields
            user = employee.user
            user.username = self.cleaned_data['username']
            user.email = self.cleaned_data['email']
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            user.save()
            
            # Update employee fields
            employee.save()
        return employee


class RoomForm(forms.ModelForm):
    """Form for adding/editing rooms"""
    class Meta:
        model = Room
        fields = ['room_number', 'room_type', 'price_per_night', 'is_available']
        widgets = {
            'room_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 101, 201A'
            }),
            'room_type': forms.Select(attrs={'class': 'form-control'}),
            'price_per_night': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '5000.00',
                'step': '0.01'
            }),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class BookingForm(forms.ModelForm):
    """Form for creating bookings"""
    class Meta:
        model = Booking
        fields = ['room', 'check_in', 'check_out']
        widgets = {
            'room': forms.Select(attrs={
                'class': 'form-control',
            }),
            'check_in': forms.DateInput(attrs={
                'class': 'form-control', 
                'type': 'date',
                'min': '2024-01-01'
            }),
            'check_out': forms.DateInput(attrs={
                'class': 'form-control', 
                'type': 'date',
                'min': '2024-01-01'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show available rooms
        self.fields['room'].queryset = Room.objects.filter(is_available=True)
        self.fields['room'].label_from_instance = lambda obj: f"Room {obj.room_number} - {obj.get_room_type_display()} (Rs. {obj.price_per_night}/night)"
    
    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        
        if check_in and check_out:
            if check_out <= check_in:
                raise forms.ValidationError("Check-out date must be after check-in date!")
            
            # Check if dates are in the past
            from datetime import date
            if check_in < date.today():
                raise forms.ValidationError("Check-in date cannot be in the past!")
        
        return cleaned_data


class ServiceForm(forms.ModelForm):
    """Form for adding/editing services"""
    class Meta:
        model = Service
        fields = ['name', 'category', 'price']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Room Cleaning, Breakfast'
            }),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '500.00',
                'step': '0.01'
            }),
        }


class ServiceOrderForm(forms.ModelForm):
    """Form for ordering services for a booking"""
    class Meta:
        model = ServiceOrder
        fields = ['service', 'quantity']
        widgets = {
            'service': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={
                'class': 'form-control', 
                'min': '1',
                'value': '1'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Show service with price
        self.fields['service'].label_from_instance = lambda obj: f"{obj.name} - Rs. {obj.price} ({obj.get_category_display()})"