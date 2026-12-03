"""Measured radial profile and watertight disk fitting from a photo outline (meters)."""
import numpy as np
import trimesh
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import pdist


def profile_parameters(dim):
    required=['outer_diameter_mm','flat_diameter_mm','center_thickness_mm','rim_thickness_mm']
    if any(not isinstance(dim.get(k),(int,float)) or not np.isfinite(dim[k]) for k in required):
        raise ValueError('Provide finite measured dimensions: '+', '.join(required))
    outer=dim['outer_diameter_mm']/2000
    flat=dim['flat_diameter_mm']/2000
    half=dim['center_thickness_mm']/2000
    edge=dim['rim_thickness_mm']/2000
    if not 0<flat<outer or not 0<edge<=half:
        raise ValueError('Require 0 < flat diameter < outer diameter and 0 < rim thickness <= center thickness')
    return outer,flat,half,edge


def half_thickness(rho, dim):
    outer,flat,half,edge=profile_parameters(dim)
    t=np.linspace(0,1,1025)
    # Short handles provide a sharper but tangent-continuous rounded taper.
    radial_handle=dim.get('radial_handle_fraction',.4/3.5)
    vertical_handle=dim.get('vertical_handle_fraction',.35/2)
    if not 0<radial_handle<1 or not 0<vertical_handle<1:
        raise ValueError('Bezier handle fractions must be between 0 and 1')
    controls=np.array([[flat,half],[flat+(outer-flat)*radial_handle,half],
                       [outer,edge+(half-edge)*vertical_handle],[outer,edge]])
    s=t[:,None]
    curve=(1-s)**3*controls[0]+3*(1-s)**2*s*controls[1]+3*(1-s)*s*s*controls[2]+s**3*controls[3]
    return np.interp(np.asarray(rho)*outer,curve[:,0],curve[:,1],left=half,right=edge)


def radial_outline(points, count=256, smooth_sigma=2.):
    theta=np.arctan2(points[:,1],points[:,0])%(2*np.pi)
    radius=np.linalg.norm(points[:,:2],axis=1)
    indices=np.floor(theta/(2*np.pi)*count).astype(int)%count
    values=np.full(count,np.nan)
    for i in range(count):
        rr=radius[indices==i]
        if len(rr): values[i]=np.percentile(rr,97)
    valid=np.isfinite(values)
    if valid.sum()<count*.25:
        raise ValueError('Insufficient angular outline coverage for a radial disk model')
    x=np.arange(count)
    values=np.interp(x,x[valid],values[valid],period=count)
    return gaussian_filter1d(values,smooth_sigma,mode='wrap')


def fit_closed(dim, radii, angular_samples=256, radial_samples=64):
    outer,flat,half,edge=profile_parameters(dim)
    radii=np.asarray(radii)
    az=np.arange(len(radii))*2*np.pi/len(radii)
    diameter=pdist(np.c_[radii*np.cos(az),radii*np.sin(az)]).max()
    radii=radii*(2*outer/diameter)
    angles=np.arange(angular_samples)*2*np.pi/angular_samples
    rr=np.interp(angles,np.arange(len(radii))*2*np.pi/len(radii),radii,period=2*np.pi)
    fractions=np.unique(np.r_[np.linspace(0,flat/outer,radial_samples//2+1),
                              np.linspace(flat/outer,1,radial_samples//2+1)])
    xy=np.vstack([np.zeros((1,2)),np.concatenate([np.c_[np.cos(angles),np.sin(angles)]*(rr*f)[:,None]
                                               for f in fractions[1:]])])
    rho=np.r_[0,np.repeat(fractions[1:],angular_samples)]
    target=half_thickness(rho,dim)
    # Front (+z) and back (-z) surfaces follow the measured symmetric profile.
    depths=[target,-target]
    v=np.vstack([np.c_[xy,depths[0]],np.c_[xy,depths[1]]]);n=len(xy);faces=[]
    for base,reverse in [(0,False),(n,True)]:
        for j in range(angular_samples):
            f=[base,base+1+j,base+1+(j+1)%angular_samples];faces.append(f[::-1] if reverse else f)
        for ring in range(len(fractions)-2):
            a=base+1+ring*angular_samples;b=a+angular_samples
            for j in range(angular_samples):
                k=(j+1)%angular_samples
                ff=[[a+j,b+j,b+k],[a+j,b+k,a+k]]
                faces.extend([f[::-1] for f in ff] if reverse else ff)
    last=n-angular_samples
    # Side wall split at z=0 (mid ring): the upper band takes only the front photo and the
    # lower band only the back photo, so textures never alternate triangle by triangle.
    mid=len(v);v=np.vstack([v,np.c_[xy[last:],np.zeros(angular_samples)]])
    for j in range(angular_samples):
        k=(j+1)%angular_samples;a=last+j;b=last+k;ma=mid+j;mb=mid+k
        faces.extend([[a,mb,b],[a,ma,mb],[ma,b+n,mb],[ma,a+n,b+n]])
    mesh=trimesh.Trimesh(v,np.array(faces),process=False)
    assert mesh.is_watertight and mesh.is_winding_consistent
    return mesh,{'top_vertex_count':n,'side_mid_ring':True,'repair':'Closed radial remesh from the outline and measured disk profile.'}
