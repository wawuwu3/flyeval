<?php

require_once "mysql.class.php";
//$conn=mysql_connect(getenv('RFLYSIM_DB_HOST') ?: '127.0.0.1', getenv('RFLYSIM_DB_USER') ?: 'root', getenv('RFLYSIM_DB_PASSWORD') ?: '');
////$conn=mysql_connect('localhost',"root","");
//if(!$conn){
//			exit('7;');
//}
$trans=$_GET["key"];

if(!(isset($_SERVER["HTTP_X_REQUESTED_WITH"]) && strtolower($_SERVER["HTTP_X_REQUESTED_WITH"])=="xmlhttprequest")){ 
    // 非ajax 请求的处理方式 		
		$iTime=$_SERVER['REQUEST_TIME'];

		$iTime=date("Y-m-d H:i:s", $iTime); 
		$iIP=$_SERVER['REMOTE_ADDR'];
		$iBrwAgent=$_SERVER['HTTP_USER_AGENT'];
		$iInput=$trans;
		$iResult="Illegal Access!";

//		if($iIP=="::1"){
//			$iLocation="";
//		}else{
//			$json=file_get_contents('http://ip.taobao.com/service/getIpInfo.php?ip='.$iIP);
//			$arr=json_decode($json);	
//			$iLocation=$arr->data->country."-".$arr->data->area."-".$arr->data->region."-".$arr->data->city."-".$arr->data->isp;	
//		}
		
		
		$iLocation="-";
		$sql="insert into usrerrdata(Time,IP,Location,BrwAgent,Input,Result) values ('$iTime','$iIP','$iLocation','$iBrwAgent','$iInput','$iResult')";
		//$sqltool1=new sqltool();
		$sqltool=new sqltool();
		$sqltool->execute_dql($sql);
		$sqltool->db_close();
    exit("Access Denied!");
};

//$trans='2,1.5,450,10,25,2;actro,C-7,,,,,,;APC,105x45,,,;Common,max 30A,,;Common,LiPo 5000mAh - 45/60C,3,,,,,,';

echo ";";


$input=explode(';',$trans);
$init=explode(',',$input[0]);
$constraint=explode(',',$input[1]);
$motor=explode(',',$input[2]);
$pro=explode(',',$input[3]);
$ESC=explode(',',$input[4]);
$bat=explode(',',$input[5]);
if(count($init)!=7 || count($constraint)!=4 || count($motor)!=10 || count($pro)!=6 || count($ESC)!=6 || count($bat)!=11)
{
	exit('8;');
}

$flagIsCoaxial=0;
if($init[0]=='TRI')
{
$xuanyi=$numProp=3;
}
if($init[0]=='Y6A')
{
$xuanyi=4.8;$numProp=6;
$flagIsCoaxial=1;
}
if($init[0]=='QUAD')
{
$xuanyi=4;$numProp=4;
}
if($init[0]=='HEXA')
{
$xuanyi=6;$numProp=6;
}
if($init[0]=='OCTO_QUAD')
{
$xuanyi=6.4;$numProp=8;
$flagIsCoaxial=1;
}
if($init[0]=='OCTO')
{
$xuanyi=8;$numProp=8;
}

$mWeightSign=$init[1];
$mPartWeightInput=$init[2];
$lFrameMM=$init[3];
$h=$init[4];
$t=$init[5];
if($init[6]==0)
{
	$cone=1.8; $ctwo=1.8;
}
if($init[6]==1)
{
	$cone=2.1; $ctwo=2.1;
}
if($init[6]==2)
{
	$cone=2.4; $ctwo=2.4;
}
if($init[6]==3)
{
	$cone=2.7; $ctwo=2.7;
}
if($init[6]==4)
{
	$cone=3; $ctwo=3;
}


$lim_bat=$constraint[0]/100;
$lim_throttle=$constraint[1]/100;
$lim_pitch=$constraint[2];
$lim_extra=$constraint[3];


if($motor[0]=="")
{
		$KV0=$motor[2];
		$II0=$motor[3];
		$UU0=$motor[4];
	if($motor[6]=='A')
	{
		$sign=1;
		$Im_max=$motor[5];
  }
	if($motor[6]=='W')
	{
		$sign=0;
		$P_max=$motor[5];
  }
	$Rm=$motor[7]/1000;
 	$lRMotorOutM=$motor[8]/2/1000;	
	
	if($motor[9]=="")
	{
		//$m_p1=4.0499;$m_p2=-0.5329;
		$mMotorWeight=0.066*$motor[8]*$motor[8]/1000;
  }else{
  	$mMotorWeight=$motor[9]/1000;
  }  	

  	
}

if($motor[0]!="")
{
	//echo $motor[0];
	$sql="select * from motor where brand='$motor[0]' and type='$motor[1]' limit 0,1";
	//echo $sql;
  
  
  if(!isset($sqltool)){$sqltool=new sqltool();}  
  $res1=$sqltool->execute_dql($sql);
  //echo $res;
  $row1=mysql_fetch_row($res1);
  $KV0=$row1[3];
  $Rm=$row1[4]/1000;
  $II0=$row1[5];
  $UU0=$row1[6];
  if($row1[8]=='W')
  {
  	$P_max=$row1[7];
  	$sign=0;
  }
  if($row1[8]=='A')
  {
  	$Im_max=$row1[7];
  	$sign=1;
  }
  $mMotorWeight=$row1[9]/1000;
  
  if($mMotorWeight<=150){
  	$mMotorRho=3500;
  }elseif($mMotorWeight>=1350){
  	$mMotorRho=2000;
  }else{
  	$mMotorRho=2000+($mMotorWeight-150)*1.25;  	
  }  
  $lRMotorOutM=sqrt($mMotorWeight/3.1415926/($row1[11]/1000)/$mMotorRho);
  
}

$Rm=$Rm*3;

if($pro[0]=="")
{
	$lDPropInch=$pro[2];
	$HH=$pro[3];
	$numPropBlade=$pro[4];
	if($pro[5]=="")
	{
		if($lDPropInch>=25){
			$mPropWeight=(0.433*$lDPropInch*$lDPropInch+9.4)*(0.15+$numPropBlade*0.425)/1000;
		}else{
			$mPropWeight=0.09*pow($lDPropInch,2.5)*(0.15+$numPropBlade*0.425)/1000;
		}
  }else{
  	$mPropWeight=$pro[5]/1000;  	
  }
  $CTCorCon=1;
  $CMCorCon=1;
}
if($pro[0]!="")
{
	$sql="select * from propeller where brand='$pro[0]' and type='$pro[1]' limit 0,1";
	if(!isset($sqltool)){$sqltool=new sqltool();}  
  $res2=$sqltool->execute_dql($sql);
  //echo $res;
  $row2=mysql_fetch_row($res2);
  $lDPropInch=$row2[2];
  $HH=$row2[3];
  $numPropBlade=$row2[4];
//  $p_p1=0.1178;$p_p2=-0.3887;
//  $mPropWeight=($p_p1*$lDPropInch*$lDPropInch+$p_p2*$lDPropInch)/1000;
	//$mPW=$row2[5];
	
	if(is_numeric($row2[5])){
		$mPropWeight=$row2[5]/1000;
	}else{
		if($lDPropInch>=25){
			$mPropWeight=(0.433*$lDPropInch*$lDPropInch+9.4)*(0.15+$numPropBlade*0.425)/1000;
		}else{
			$mPropWeight=0.09*pow($lDPropInch,2.5)*(0.15+$numPropBlade*0.425)/1000;
		}				
	}
	
	
  $CTCorCon=$row2[8];
  $CMCorCon=$row2[9];  
  
}


if($bat[0]=="")
{
	   if($bat[4]=='Li-Po')
		   $Ub=3.7;
	   if($bat[4]=='HV-LiPo')
		   $Ub=3.8;
	   if($bat[4]=='Ni-MH')
		   $Ub=1.25;
	   $Snum=$bat[5];
	   $Pnum=$bat[6];
	   $C=$bat[7];
	   
	   $Cb_max=$bat[8];
	//   $pat='/^(\d*)C.{1}(\d*)C$/i';   
	//  if(preg_match($pat, $bat[8], $match)){
	//   	$Cb_max=$match[1];
	//   	$Cb_max_max=$match[2];
	//   	
	//  }else{
	//   	$Cb_max=20;
	//   	$Cb_max_max=30;  	  	
	//  }
	  
	 if(is_numeric($bat[9])){
	 		$Rp=$bat[9]/1000; 	
	 }else{
	 		$Rp=1/(6.424+21.09*$C/1000+1.226*$C*$Cb_max/1000)*$Snum/$Pnum;
	 		if($bat[4]=='Ni-MH'){
	 			$Rp=0.002*$Snum/$Pnum;
	 		}	 		
	 }

	 $C=$C*$Pnum;
	 $Ub=$Ub*$Snum;
	 if($bat[10]=="")
	 {
		 $mBatteryWeight=(5.78+23.4*$C/1000+0.04361*$C*$Cb_max/1000)/1000*$Pnum*$Snum;
 		 if($bat[4]=='Ni-MH'){
 			 $mBatteryWeight=70*$Snum*$Pnum/1000;
 		 }		 
	 }else{
	 	 $mBatteryWeight=$bat[10]/1000;
	 }
}elseif($bat[0]=='Common')
{
	$Snum=$bat[2];
	$Pnum=$bat[3];
	$sql="select * from battery where brand='Common' and type='$bat[1]' limit 0,1";
  //$sqltool4=new sqltool();
  if(!isset($sqltool)){$sqltool=new sqltool();}  
  $res4=$sqltool->execute_dql($sql);
  $row4=mysql_fetch_row($res4);
  $C=$row4[2];
  //$Rp=$row4[3];
  $Cb_max=$row4[5];
  if(is_numeric($row4[3])){
  	$Rp=$row4[3];
  }else{
  	$Rp=1/(6.424+21.09*$C/1000+1.226*$C*$Cb_max/1000);	
  }    
  
  if(is_numeric($row4[4])){
  	$mBatteryWeight=$row4[4]/1000;
  }else{
  	$mBatteryWeight=(5.78+23.4*$C/1000+0.04361*$C*$Cb_max/1000)/1000;
  }
  
  $Ub=$row4[7];  
  $Rp=$Rp*$Snum/$Pnum;
	$Ub=$Ub*$Snum;
	$C=$C*$Pnum;
	//$Cb_max=$Cb_max*$Pnum;	
  $mBatteryWeight=$mBatteryWeight*$Snum*$Pnum;
    
}
else
{
  $sql5="select * from battery where brand='$bat[0]' and type='$bat[1]' limit 0,1";
    
  //电池串并联
  $SBnum=$bat[2];
	$PBnum=$bat[3];	
	
	//单节电池性能
  if(!isset($sqltool)){$sqltool=new sqltool();}  
  $res5=$sqltool->execute_dql($sql5);
  $row5=mysql_fetch_row($res5);
	$Snum=$row5[8];
  $Pnum=1;
  $C=$row5[2];
  $Cb_max=$row5[5];
  
  //如果内阻为空，用估计算法
  if(is_numeric($row5[3])){
  	$Rp=$row5[3];
  }else{
  	$Rp=1/(6.424+21.09*$C/1000+1.226*$C*$Cb_max/1000);
  	$Rp=$Rp*$Snum/$Pnum;
  }    
  
  $mBatteryWeight=$row5[4]/1000;
  $Ub=$row5[7];
  
  //电池串并联
  $Ub=$Ub*$SBnum;
  $C=$C*$PBnum;
  $Rp=$Rp*$SBnum/$PBnum;
  $mBatteryWeight=$mBatteryWeight*$SBnum*$PBnum;
     
}
$Ub=$Ub*1.092;

$eff=0.97;
if($ESC[0]=="")
{
	$Ie_max=$ESC[2];
	$VeMax=$ESC[3]*4.2;
	
	if($ESC[4]==""){
		$Re=$VeMax/$Ie_max*0.04;
		$eff=0.95;
	}else{
		$Re=$ESC[4]/1000;	
		$eff=0.98*($VeMax*$Ie_max-$Ie_max*$Ie_max*$Re)/($VeMax*$Ie_max);
	}
	
	
	if($ESC[5]=="")
	{
		$mESCWeight=($VeMax*$Ie_max*0.02376+16.04)/1000;
  }
  if($ESC[5]!="")
  $mESCWeight=$ESC[5]/1000;
}else{
	
  $sql="select * from esc where brand='$ESC[0]' and type='$ESC[1]' limit 0,1";
  //$sqltool3=new sqltool();
  if(!isset($sqltool)){$sqltool=new sqltool();}
  $res3=$sqltool->execute_dql($sql);
  $row3=mysql_fetch_row($res3);
  $Ie_max=$row3[4];
  if(is_numeric($row3[2])){
	  $Re=$row3[2];  	
  }else{
  	if(is_numeric($row3[8])){
  		$eff=$row3[8];
  	}else{
  		$eff=0.95;
  	}
  	
  	
  	if(is_numeric($row3[6])){
  		$Re=$row3[6]*4.2/$Ie_max*(1-$eff); 
  	}else{  		
	  	$Re=$Ub*1.05/$Ie_max*(1-$eff);  		
  	}  	  	
  }
  $mESCWeight=$row3[3]/1000;
  
  if(is_numeric($row3[6])){
  	$VeMax=$row3[6]*4.2;
  }else{
  	$VeMax=$Ub*1.3;
  }  
}

if($Ub>$VeMax*1.4){
	exit('9;');
}

if($mWeightSign==0)
{
	$mTotalWeightKg=$mPartWeightInput;
	if($mPartWeightInput<=($mPropWeight*$numProp+$mMotorWeight*$numProp+$mESCWeight*$numProp+$mBatteryWeight)/0.9)
{
	exit('11;');
}
}
if($mWeightSign==1)
{
	$mTotalWeightKg=$mPartWeightInput+($mPropWeight*$numProp+$mMotorWeight*$numProp+$mESCWeight*$numProp+$mBatteryWeight)/0.75;
}
if($mWeightSign==2)
{
	$mTotalWeightKg=$mPartWeightInput+$mPropWeight*$numProp+$mMotorWeight*$numProp+$mESCWeight*$numProp+$mBatteryWeight;
}


$pie=3.1415926;
$g=9.8;
$mu=1;
$L=$mTotalWeightKg*$g/$xuanyi;
$H=$HH*2.54/100;
$lDPropM=$lDPropInch*2.54/100;
$yipsi=0.85;
$arfa0=0;
$KcD=1/5;
$lada=0.75;
$theta=atan($H/($pie*$lDPropM));
$arfa=$yipsi*$theta;
$arfa_abs=$arfa-$arfa0;
$c=$KcD*$lDPropM;
$A=$lDPropM/$c;
//$K0=0.1;
//$CL=180/$pie*$K0*$arfa_abs/(1+18.2*$K0/$A);
$K0=6.11;
$CL=$K0*$arfa_abs/(1+$K0/($pie*$A));
$Sa=$numPropBlade/2*$lada*$lDPropM*$c;
$kasi=0.5;
$Ai=$mu/($pie*$A);
$Cfd=0.01;
$CD=$Cfd+$Ai*$CL*$CL;
//$gama=atan($CD/$CL);
//$CM=$CL*sin($gama)+$CD*cos($gama);
$CM=$pie*$pie*$CD*$kasi*$kasi*$lada*$numPropBlade/4/$A;

$Pow2_0_1 = 1.07177346; //2^0.1
//$numPropBlade -> $numPropBlade^0.9*2^0.1;
$CT=0.25*$pie*$pie*$pie*$lada*$kasi*$kasi*pow($numPropBlade,0.9)*$Pow2_0_1*$K0*($arfa_abs/($pie*$A+$K0));

$CM=$CM*$CTCorCon;
$CT=$CT*$CMCorCon;


$AxisNum = $numProp;
if($flagIsCoaxial>0.5){
	$AxisNum=$AxisNum/2.0;
}
$AxisAngSin=sin(3.1415926/$AxisNum);
if(($lFrameMM*$AxisAngSin/1000)<=1.03*$lDPropM)
{
	
	exit('5;');
}


$rho0=1.293;
$Pa=exp(5.25885*log(288.15-0.0065*$h)-18.2573)/1000000;
$rho=$rho0*273/(273+$t)*$Pa/0.1013;

//$Nrps=sqrt($L/(0.5*$CL*$rho*$Sa))/($pie*$kasi*$lDPropM);
$Nrps=sqrt($L/($CT*$rho*$lDPropM*$lDPropM*$lDPropM*$lDPropM));

$Nrpm=$Nrps*60;
$wRadPerS=$Nrps*2*$pie;


//$M=0.25*$CM*$rho*$Sa*$lDPropM*($pie*$kasi*$Nrps*$lDPropM)*($pie*$kasi*$Nrps*$lDPropM);
//$M=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi*$Nrps*$lDPropM)*($pie*$kasi*$Nrps*$lDPropM)*$numPropBlade;
$M=$CM*$rho*pow($lDPropM,5)*$Nrps*$Nrps;

$CLw=$L/$wRadPerS/$wRadPerS;
$CMw=$M/$wRadPerS/$wRadPerS;


$ke=($UU0-$II0*$Rm)/($KV0*$UU0);
$kt=9.55*$ke;
$T0=$kt*$II0;
$Im=($M+$T0)/$kt;

$Ea=$ke*$Nrpm;
$Um=$Ea+$Im*$Rm;

//$NN0=$KV0*$UU0;
//$Pfe0=$UU0*$II0-$II0*$II0*$Rm;
//$N_p=$KV0*$Um;
//for($k=1;$k<1001;$k++)
//{
//$zhishu=pow(($N_p/$NN0),1.3)/$ke/$N_p;
//$I0_p=$Pfe0*$zhishu;
//$Um=$ke*$N_p+$I0_p*$Rm;
//$N_p=$KV0*$Um;
//}
//$Im=$M/$kt+$I0_p;
//$Um=$Ea+$Im*$Rm;


//$Ueo=$Um+$Im*$Re;
//
//$Pei=$Ueo*$Im;

$Pei=$Um*$Im/$eff;

//$eff
//$Ie=($Ub-sqrt($Ub*$Ub-4*$Rp*$Pei))/2/$Rp;
$Ie=($Ub-sqrt($Ub*$Ub-4*$Rp*$Pei*$xuanyi))/2/$Rp/$xuanyi;


//$percent=$Ueo/$Ub*100;
//$Ie=$Im*$percent/100;

$Ib=$xuanyi*$Ie+$lim_extra;

$Ue=$Ub-$Ib*$Rp;

$percent=$Um/$Ue*100;

$C0=$lim_bat*$C;
$t_loiter=($C-$C0)/1000*3600/$Ib/60;
$power_loiter=2*$pie*$Nrpm/60*$M;
$efficiency_loiter=$xuanyi*2*$pie*$Nrps*$M/($Ub*$Ib)*100;

//求解最大油门状态
//$Ea1=0.5*$Ub;
//for($k=1;$k<1001;$k++)
//{
//        $N1=$Ea1/$ke;
        //$M1=0.25*$CM*$rho*$Sa*$lDPropM*($pie*$kasi*$N1/60*$lDPropM)*($pie*$kasi*$N1/60*$lDPropM);
//		$M1=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi*$N1/60*$lDPropM)*($pie*$kasi*$N1/60*$lDPropM)*$numPropBlade;
//        $Im1=($M1+$T0)/$kt;
//        $Ie1=$Im1;
//        $Ib1=$Ie1*$xuanyi+1;
//        $Ue1=$Ub-$Ib1*$Rp;
//        $Um1=$Ue1-$Im1*$Re;
//        $Ea1=$Um1-$Rm*$Im1;
//}

//$coef=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi/60*$lDPropM)*($pie*$kasi/60*$lDPropM)*$numPropBlade;

//$coef=CM*rho*Dp^4/60/60, M=$coef*N^2
$coef=$CM*$rho*$lDPropM*$lDPropM*$lDPropM*$lDPropM*$lDPropM/60/60;

$Rtotal=$Rm+$Re+$xuanyi*$Rp;
$distinguish=sqrt($ke*$ke-4*$coef*$Rtotal/$kt*($T0*$Rtotal/$kt-$Ue));
$N1=(-$ke+$distinguish)/(2*$coef/$kt*$Rtotal);

//$M1=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi*$N1/60*$lDPropM)*($pie*$kasi*$N1/60*$lDPropM)*$numPropBlade;
$M1=$coef*$N1*$N1;

$Im1=($M1+$T0)/$kt;
$Ie1=$Im1;
$Ib1=$Ie1*$xuanyi;
$Ue1=$Ub-$Ib1*$Rp;
$Um1=$Ue1-$Im1*$Re;

if($sign==1)
{
	if($Ie1>=1.4*$Im_max)
	{
	exit('1;');
  }
}

if($sign==0)
{
	if($Ie1>=1.5*($P_max/$Ub))
	{
	exit('1;');
  }
}

if($Ie1>1.4*$Ie_max)
exit('2;');
if($Ib1>=($Cb_max*$C))
{
  
  exit('3;');
}


//$T_max=0.5*$CL*$rho*$Sa*($pie*$kasi*$N1/60*$lDPropM)*($pie*$kasi*$N1/60*$lDPropM)*$xuanyi;

$T_max=$CT*$rho*($N1/60)*($N1/60)*$lDPropM*$lDPropM*$lDPropM*$lDPropM*$xuanyi;
//0.5*$CL*$rho*$Sa*($pie*$kasi*$N1/60*$lDPropM)*($pie*$kasi*$N1/60*$lDPropM)*$xuanyi;

$acc=($T_max-$mTotalWeightKg*$g)/$mTotalWeightKg;
$power_max=2*$pie*$N1/60*$M1;
$efficiency_max=$xuanyi*2*$pie*$N1/60*$M1/($Ub*$Ib1)*100;
$t1=($C-$C0)/1000*3600/$Ib1/60;


//最大负载，起飞油门小于90%
//$Ea2=0.5*$Ub;
//for($k=1;$k<5001;$k++)
//{
//        $N2=$Ea2/$ke;
        //$M2=0.25*$CM*$rho*$Sa*$lDPropM*($pie*$kasi*$N2/60*$lDPropM)*($pie*$kasi*$N2/60*$lDPropM);
//		$M2=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi*$N2/60*$lDPropM)*($pie*$kasi*$N2/60*$lDPropM)*$numPropBlade;
//        $Im2=($M2+$T0)/$kt;
//        $Ie2=$Im2*0.8;
//        $Ib2=$xuanyi*$Ie2+1;
//        $Ue2=$Ub-$Ib2*$Rp;
//        $Um2=$Ue2*0.8-$Im2*$Re;
//        $Ea2=$Um2-$Rm*$Im2;
//}

//$coef=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi/60*$lDPropM)*($pie*$kasi/60*$lDPropM)*$numPropBlade;
$Rtotal=$Rm+$Re+$lim_throttle*$lim_throttle*$xuanyi*$Rp;
$distinguish=sqrt($ke*$ke-4*$coef*$Rtotal/$kt*($T0*$Rtotal/$kt-$lim_throttle*$Ue));
$N2=(-$ke+$distinguish)/(2*$coef/$kt*$Rtotal);

//$M2=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi*$N2/60*$lDPropM)*($pie*$kasi*$N2/60*$lDPropM)*$numPropBlade;
$M2=$coef*$N2*$N2;

$Im2=($M2+$T0)/$kt;
$Ie2=$Im2*$lim_throttle;
$Ib2=$Ie2*$xuanyi;
$Ue2=$Ub-$Ib2*$Rp;
$Um2=$Ue2*$lim_throttle-$Im2*$Re;

//$Load_max=0.5*$CL*$rho*$Sa*($pie*$kasi*$N2/60*$lDPropM)*($pie*$kasi*$N2/60*$lDPropM);
$Load_max=$CT*$rho*($N2/60)*($N2/60)*$lDPropM*$lDPropM*$lDPropM*$lDPropM;


//max load
$Load=$Load_max*$xuanyi/$g-$mTotalWeightKg;
if($Load<=0)
{  
   exit('4;');
}
//max $pitch
$pitch=acos($mTotalWeightKg/($Load_max*$xuanyi/$g))*180/$pie;
if($pitch>$lim_pitch)
{
	$pitch=$lim_pitch;
}
//$rho0=1.293;
//$Pa=exp(5.25885*log(288.15-0.0065*$h)-18.2573)/1000000;
//$rho=$rho0*273/(273+$t)*$Pa/0.1013;
//$rho_limit=$mTotalWeightKg*$g/$xuanyi/(0.5*$CL*$Sa*($pie*$kasi*$N2/60*$lDPropM)*($pie*$kasi*$N2/60*$lDPropM));
$rho_limit=$mTotalWeightKg*$g/$xuanyi/($CT*($N2/60)*($N2/60)*$lDPropM*$lDPropM*$lDPropM*$lDPropM);


$Pa_limit=$rho_limit*(273+$t)*0.1013/$rho0/273;
$h_limit=(288.15-exp((log($Pa_limit*1000000)+18.2573)/5.25885))/0.0065;

if($h>=$h_limit)
{
	
	exit('6;');
}	

//the max distance
$i=0; $flytime=0;$distance=0;$velocity=0;
$area=($lFrameMM/1000/1.414)*($lFrameMM/1000/1.414)*0.75;
$cone=$cone*0.6;//*($percent/100)*($percent/100)*($percent/100);
$ctwo=$ctwo*0.6;
//$cone=3;$ctwo=1.5;
for($sita=0;$sita<($pitch*$pie/180);$sita=$sita+0.01)
{
$Cd=$cone*(1-cos($sita)*cos($sita)*cos($sita))+$ctwo*(1-sin($sita)*sin($sita)*sin($sita));
$V=sqrt(2*$mTotalWeightKg*tan($sita)*$g/$Cd/$rho/$area);
$T=$mTotalWeightKg*$g/cos($sita)/$xuanyi;
//$speed=sqrt(2*$T/$Sa/$CL/$rho-$V*sin($sita)*$V*sin($sita))*60/$pie/$kasi/$lDPropM;
//$speed=sqrt(2*$T/$Sa/$CL/$rho)*60/$pie/$kasi/$lDPropM;

$speed=sqrt($T/($CT*$rho/60/60*$lDPropM*$lDPropM*$lDPropM*$lDPropM));



//$M_s=0.25*$CM*$rho*$Sa*$lDPropM*($pie*$kasi*$speed/60*$lDPropM)*($pie*$kasi*$speed/60*$lDPropM);
//$M_s=0.25*$CD*$rho*$Sa*$lDPropM*($pie*$kasi*$speed/60*$lDPropM)*($pie*$kasi*$speed/60*$lDPropM)*$numPropBlade;
$M_s=$coef*$speed*$speed;


$Im_s=($M_s+$T0)/$kt;
$Um_s=$ke*$speed+$Im_s*$Rm;
$Ueo_s=$Um_s+$Im_s*$Re;
$percent_s=$Ueo_s/$Ue;
$Ib_s=$xuanyi*$percent_s*$Im_s+$lim_extra;
$t_s=(1-$lim_bat)*$C/1000*3600/$Ib_s;
$S=$V*$t_s;
$flytime=$flytime+$t_s;

if($i==0){
	$distance=$S;
	$velocity=$V;
}else{
  if($S>=$distance){
     $distance=$S;
  }	
	if($V>$velocity){
		$velocity=$V;  
	}
}
	$i++;
}
$number=$i;


$flytime=$flytime/$number/60;
/*
$distance=$S[0];
for($i=0;$i<$number;$i++)
{
    if($S[$i]>$distance)
	{
        $distance=$S[$i];
    }
}
//$velocity=max($V);
$velocity=$V[0];
for($i=0;$i<$number;$i++)
{
	if($V[$i]>$velocity)
	$velocity=$V[$i];
}
*/

$velocity1=0.8*$velocity;
if($velocity1<0.2)
{
	$wind='no ability';
}
elseif($velocity1<=1.5)
{
$wind=0;
}
elseif($velocity1<=3.3)
{
$wind=1;
}
elseif($velocity1<=5.4)
{
$wind=2;
}
elseif($velocity1<=7.9)
{
$wind=3;
}elseif($velocity1<=10.7)
{
$wind=4;
}elseif($velocity1<=13.8)
{
$wind=5;
}elseif($velocity1<=17.1)
{
$wind=6;
}elseif($velocity1<=20.7)
{
$wind=7;
}elseif($velocity1<=24.4)
{
$wind=8;
}elseif($velocity1<=28.4)
{
$wind=9;
}elseif($velocity1<=32.6)
{
$wind=10;
}elseif($velocity1<=36.9)
{
$wind=11;
}
else
{
$wind=12;
}


//计算转动惯量
$mFrame=0.19*$mTotalWeightKg;
$mPow=$mPropWeight+$mMotorWeight+$mESCWeight;
$mLoad=$mTotalWeightKg*0.81-$mPow*$numProp-$mBatteryWeight;
if($mLoad<0){
	 $mLoad=0;
}
$mBodyOther=0.4*$mFrame;
if($flagIsCoaxial==1){
		$numArm=$numProp/2;
		$mBody=6/(6+1.3*$numArm)*0.6*$mFrame;
		$mArm=1.3/(6+1.3*$numArm)*0.6*$mFrame;
		$mPow=2*$mPow;
}else{
		$numArm=$numProp;
		$mBody=6/(6+$numArm)*0.6*$mFrame;
		$mArm=1/(6+$numArm)*0.6*$mFrame;
}
$mPow=$mPow*1.2;
$mLoadTotal=$mLoad+$mBodyOther;
$lRFrameM=$lFrameMM/1000/2;
$lRPropM=$lDPropM/2;
$lBody=($lRFrameM-$lRPropM)*0.7;
if($lBody<0.3*$lRFrameM){
	$lBody=0.3*$lRFrameM;
}
if($lBody>0.45*$lRFrameM){
	$lBody=0.45*$lRFrameM;
}
$lABody=$lBody*1.4142136/2;
$lABattery=$lABody/2;
$lALoad=$lABody/2;
$lHBattery=0.1*$lRFrameM;
$lHLoad=0.2*$lRFrameM;
$lArm=$lRFrameM-$lBody;
$lRRam=$lBody+$lArm/2;
$Jxx=$numArm/2*$mPow*$lRFrameM*$lRFrameM+$numArm/6*$mArm*(3*$lRFrameM*$lRFrameM+$lArm*$lArm-3*$lArm*$lRFrameM)+1/12*$mBody*$lABody*$lABody;
$Jxx=$Jxx+1/12*$mBatteryWeight*$lABattery*$lABattery+$mBatteryWeight*$lHBattery*$lHBattery+1/12*$mLoadTotal*$lALoad*$lALoad+$mLoadTotal*$lHLoad*$lHLoad;
$Jyy=$Jxx;
$Jzz=$numArm*$mPow*$lRFrameM*$lRFrameM+$numArm/3*$mArm*$lArm*$lArm+$mArm*$lRFrameM*$lRFrameM+1/6*$mBody*$lABody*$lABody+1/6*$mBatteryWeight*$lABattery*$lABattery+1/6*$mLoadTotal*$lALoad*$lALoad;


//螺旋桨螺纹口占据很大重量，叶片等效长度需要校正，电机转子只占重量的一小部分
$JmotorProp=1/4*$mPropWeight*($lRPropM*2*0.53)*($lRPropM*2*0.53)+$mMotorWeight*0.35*($lRMotorOutM*0.6)*($lRMotorOutM*0.6);


$KeRps=$ke*60/2/$pie;
$KtRps=$kt;


$CA0=1/$JmotorProp*(-$KeRps*$KtRps/$Rm-$CMw*$wRadPerS);
$CB0=$Ue/$JmotorProp*$KtRps/$Rm;

$CCR=$N1/60*2*$pie/1.2;
$CTm=-1/$CA0*0.05;
$CWb=$wRadPerS-$CCR*$Um/$Ue;


$sita=10/180*$pie;
$Cdd=$cone*(1-cos($sita)*cos($sita)*cos($sita))+$ctwo*(1-sin($sita)*sin($sita)*sin($sita));
$CdOut=1/2*$rho*$area*$Cdd;
$CMdOut=0.01/0.073*$CdOut;


$t_loiter=round($t_loiter,2);
$percent=round($percent,1);
$Ie=round($Ie,2);
$Nrpm=round($Nrpm,1);
$power_loiter=round($power_loiter,1);
$Ue=round($Ue,1);
$Ib=round($Ib,1);
$efficiency_loiter=round($efficiency_loiter,1);
$t1=round($t1,1);
$T_max=round($T_max,1);
$Im1=round($Im1,1);
$N1=round($N1,1);
$power_max=round($power_max,1);
$Ue1=round($Ue1,1);
$Ib1=round($Ib1,1);
$efficiency_max=round($efficiency_max,1);
$flytime=round($flytime,1);
$pitch=round($pitch,1);
$acc=round($acc,1);
$Load=round($Load,2);
//$h_limit=round($h_limit,1);
//$distance=round($distance,1);
$velocity=round($velocity,1);
//echo $t_loiter.",";
$t_loiter_percent=round($t_loiter/($t_loiter+21)*100,1);
//echo $Load.",";
$Load_percent=round($Load/($Load+1)*100,1);
//echo $h_limit.",";
$h_limit_percent=round($h_limit/($h_limit+3000)*100,1);
//echo $distance.",";
$distance_percent=round($distance/($distance+5000)*100,1);
//echo $velocity.",";
$velocity_percent=round($velocity/($velocity+10)*100,1);
//echo "<br>";
//echo $t_loiter.",".$percent.",".$Ie.",".$Nrpm.",".$power_loiter.",".$Ue.",".$Ib.",".$efficiency_loiter.";".$t1.",".$T_max.",".$Im1.",".$N1.",".$power_max.",".$Ue1.",".$Ib1.",".$efficiency_max.";".$flytime.",".$Load.",".$h_limit.",".$pitch.",".$velocity.",".$distance.",".$acc.",".$wind.";";
//echo "<br>";

$distance=round($distance/1000,2);
$h_limit=round($h_limit/1000,2);


$mTotalWeightKg=round($mTotalWeightKg,2);

$warning="";
if($percent>80 && $efficiency_loiter<=50)
$warning="31".","."32";
elseif($percent>80)
$warning=31;
elseif($efficiency_loiter<=50)
$warning=32;

$AAA=";".$warning.";".$t_loiter.",".$percent.",".$Ie.",".$Nrpm.",".$power_loiter.",".$Ue.",".$Ib.",".$efficiency_loiter.";".$t1.",".$T_max.",".$Im1.",".$N1.",".$power_max.",".$Ue1.",".$Ib1.",".$efficiency_max.";".$flytime.",".$mTotalWeightKg.",".$Load.",".$h_limit.",".$pitch.",".$velocity.",".$distance.",".$wind.";".$t_loiter.",".$t_loiter_percent.",".$Load.",".$Load_percent.",".$h_limit.",".$h_limit_percent.",".$distance.",".$distance_percent.",".$velocity.",".$velocity_percent;
$AAA=$AAA.";".$mTotalWeightKg.",".$g.",".sprintf("%.3e",$Jxx).",".sprintf("%.3e",$Jyy).",".sprintf("%.3e",$Jzz).",".$lRFrameM.",".sprintf("%.3e",$CLw).",".sprintf("%.3e",$CMw).",".round($CCR,2).",".round($CWb,2).",".sprintf("%.2e",$JmotorProp).",".round($CTm,4).",".sprintf("%.3e",$CdOut).",".sprintf("%.3e",$CMdOut);
echo $AAA;

$iTime=$_SERVER['REQUEST_TIME'];

$iTime=date("Y-m-d H:i:s", $iTime); 
$iIP=$_SERVER['REMOTE_ADDR'];
$iBrwAgent=$_SERVER['HTTP_USER_AGENT'];
$iInput=$trans;
$iResult=$AAA;

//$content = file_get_contents("http://api.map.baidu.com/location/ip?ak=snxmq1vQZrTpDuG0u4Qx4sicngj1rpsn&ip={$iIP}&coor=bd09ll");
//$arr=json_decode($content);




//if($iIP=="::1"){
//	$iLocation="";
//}else{
//	$json=file_get_contents('http://ip.taobao.com/service/getIpInfo.php?ip='.$iIP);
//	$arr=json_decode($json);	
//	$iLocation=$arr->data->country."-".$arr->data->area."-".$arr->data->region."-".$arr->data->city."-".$arr->data->isp;	
//}

$iLocation='-';

//$CLwRound=sprintf("%.3e",$CLw);
//$CMwRound=sprintf("%.3e",$CMw);

//$JmotorProp=1/3*$mPropWeight*$numPropBlade*$lRPropM*$lRPropM+1/2*$mMotorWeight*$lRMotorOutM*$lRMotorOutM;

//$iFeedback="Cd=".$CdOut.",mPropWeight=".$mPropWeight.",".$lRPropM.",".$mMotorWeight.",".$lRMotorOutM."Ke=".$KeRps.",Kt=".$KtRps.",".","."Jxx=".round($Jxx,6).", Jyy=".round($Jyy,6).", Jzz=".round($Jzz,6).", JmotorProp=".round($JmotorProp,9).", CLw=".$CLwRound.", CMw=".$CMwRound.", CR=".sprintf("%.4e",$CCR).", CWb=".sprintf("%.4e",$CWb).", CTm=".sprintf("%.4e",$CTm);


$sql="insert into usrdata(Time,IP,Location,BrwAgent,Input,Result) values ('$iTime','$iIP','$iLocation','$iBrwAgent','$iInput','$iResult')";
//$sqltool1=new sqltool();
if(!isset($sqltool)){$sqltool=new sqltool();}
$sqltool->execute_dql($sql);
$sqltool->db_close();

?>