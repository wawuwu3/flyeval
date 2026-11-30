<?php

require_once "mysql.class.php";

$trans=$_GET["key"];

$sqltool=new sqltool();

if(!(isset($_SERVER["HTTP_X_REQUESTED_WITH"]) && strtolower($_SERVER["HTTP_X_REQUESTED_WITH"])=="xmlhttprequest")){ 
    // ��ajax ����Ĵ�����ʽ 
		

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
		$sqltool->execute_dql($sql);    
    
    exit("Access Denied!");    
};


$input=explode(',',$trans);
$inCopterType=$input[0];
$inCPTemp=explode(':',$inCopterType);
$inAxesNum=$inCPTemp[0];
$inSPropsNum=$inCPTemp[1];
$inWeiSign=$input[1];
$inTotWei=$input[2];
$inHovTime=$input[3];
$inAlt=$input[4];

$inDdataSelect = $input[7];

$dsgnArray=array(
array(1,0,0), //��ͣ
array(0,1,0),  //����
array(0,0,1),  //�ؼ�
array(0.3,0.5,0.2), //����
array(0.2,0.2,0.6), //����
array(0.4,0.6,0), //ֲ��
array(0.4,0.4,0.2), //����
array(0.4,0.4,0.2), //Ѳ��
array(0.7,0.2,0.1) //���
);


$inDesgnSgn=$input[5];

$inCDsgnHv=$dsgnArray[$inDesgnSgn][0];   //��ͣȨ��
$inCDsgnLd=$dsgnArray[$inDesgnSgn][1];   //����Ȩ��
$inCDsgnMv=$dsgnArray[$inDesgnSgn][2];   //����Ȩ��

//echo "AxesNum : $inAxesNum <br>";
//echo "SPropsNum : $inSPropsNum <br>";
//echo "WeiSign : $inWeiSign <br>";
//echo "TotWei : $inTotWei <br>";
//echo "HovTime : $inHovTime <br>";
//echo "Alt : $inAlt <br>";
//echo "CDsgnHv : $inCDsgnHv <br>";
//echo "CDsgnLd : $inCDsgnLd <br>";
//echo "CDsgnMv : $inCDsgnMv <br>";

if($inSPropsNum==1){
	$TotWeiSign=1;
	$armWeiSign=1.05;
}else{
	$TotWeiSign=0.8;
	$armWeiSign=1.15;
}

$sHvWeiKg=$inTotWei/$inAxesNum/$inSPropsNum/$TotWeiSign;

//$t=25;
//$Pa=exp(5.25885*log(288.15-0.0065*$inAlt)-18.2573)/1000000;
//$rho=$rho0*273/(273+$t)*$Pa/0.1013;

$sHvWeiKg0m=$sHvWeiKg;

$hvThrLd=0.75;
$hvThrMv=0.2;
$hvThrHV=0.47;

$hvThr=($inCDsgnHv*$hvThrHV+$hvThrMv*$inCDsgnMv+$hvThrLd*$inCDsgnLd);


$sWeigKg=$sHvWeiKg0m/$hvThr;
$sPropWeig=$sWeigKg*1000;

$PowDen=140;
$AirRho0=1.293;
$t=25-6*$inAlt/1000;
$Pa=exp(5.25885*log(288.15-0.0065*$inAlt)-18.2573)/1000000;
$AirDen=$AirRho0*273/(273+$t)*$Pa/0.1013;
$HovGama=$hvThr;
$AxisSign=$inSPropsNum;
$NumMot=$inSPropsNum*$inAxesNum;
//$LoadWei=round($inTotWei*$rho0/$rho,4);
$LoadWei=$inTotWei;
$HovTime=$inHovTime;
$WeiSign=$inWeiSign;

$BattType='LiPo';

require_once dirname(__FILE__) . '/shice_filter.php';
$baseTable = 'remodel_uavprop10k_test';
$searchCoeff = 1.2;
// 数据库模式：$inDdataSelect==9「全部数据库」搜全表；否则「实测数据库」（默认）只搜有实测曲线的型号。
// 用子查询把表限制到实测清单，下方所有 select ... from $databaseName 自动过滤，无需逐条改 SQL。
if ($inDdataSelect == 9) {
	$databaseName = $baseTable;
} else {
	$databaseName = '(SELECT * FROM ' . $baseTable . ' WHERE ' . shice_model_in_sql() . ') AS shice_t';
}


if($inWeiSign==0){		//echo $sql."<br>";
		//echo $sql;
		
		if($AxisSign==1){
			$reqMaxThrust = $inTotWei/$NumMot/$hvThr;
			$truHovThrust = $inTotWei/$NumMot;
		}else{
			$reqMaxThrust = $inTotWei/$NumMot/$hvThr/0.8;
			$truHovThrust = $inTotWei/$NumMot/0.8;
		}		
				
		$sql="select * from $databaseName where abs(MAXTHRUST(MotorKV,VoltageV,MaxSpeed,MaxThrustKg,$AirDen)-$reqMaxThrust)/$reqMaxThrust < 0.05*$searchCoeff  and (0.84*$inTotWei-MassMotPropESC*$inAxesNum*$inSPropsNum*1.05)/$inTotWei>0.2 order by (1.0*VoltageV/12+2*abs(MAXTHRUST(MotorKV,VoltageV,MaxSpeed,MaxThrustKg,$AirDen)-$reqMaxThrust)/$reqMaxThrust-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC-PropDiaInch/20*0.4) ASC limit 40";
		
		$res1=$sqltool->execute_dql($sql);
		if(mysql_num_rows($res1)<=10){
			$sql="select * from $databaseName where abs(MAXTHRUST(MotorKV,VoltageV,MaxSpeed,MaxThrustKg,$AirDen)-$reqMaxThrust)/$reqMaxThrust < 0.1*$searchCoeff  and (0.84*$inTotWei-MassMotPropESC*$inAxesNum*$inSPropsNum*1.05)/$inTotWei>0.2 order by (1.0*VoltageV/12+2*abs(MAXTHRUST(MotorKV,VoltageV,MaxSpeed,MaxThrustKg,$AirDen)-$reqMaxThrust)/$reqMaxThrust-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC-PropDiaInch/20*0.4) ASC limit 30";
			//echo $sql;
			$res1=$sqltool->execute_dql($sql);
			if(mysql_num_rows($res1)<=10){
				$sql="select * from $databaseName where abs(MAXTHRUST(MotorKV,VoltageV,MaxSpeed,MaxThrustKg,$AirDen)-$reqMaxThrust)/$reqMaxThrust < 0.15*$searchCoeff  and (0.84*$inTotWei-MassMotPropESC*$inAxesNum*$inSPropsNum*1.05)/$inTotWei>0.2 order by (1.0*VoltageV/12+2*abs(MAXTHRUST(MotorKV,VoltageV,MaxSpeed,MaxThrustKg,$AirDen)-$reqMaxThrust)/$reqMaxThrust-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC-PropDiaInch/20*0.4) ASC limit 25";
				//echo $sql;
				$res1=$sqltool->execute_dql($sql);		
			}
		}
		echo ";";
		if(mysql_num_rows($res1)==0){
			exit('12;');
		}


		$i=0;
		$sqlArray = array();
		$fineArrayIndex = array();
		$temNum=0;
		while($row = mysql_fetch_array($res1))
		{
		  $i=$i+1;
		  $sqlArray[$i-1]=$row;
		 //echo $i." ".(abs($row['MaxThrustKg']-$sPropWeig)/$sPropWeig+$row['VoltageV']/20)." ".$row['MotorModel']." ".$row['VoltageV']." ".$row['MaxThrustEff'];
		 // echo "<br />";


		$Rho0=1.293;
		$KE=0.97*1/$row["MotorKV"];
		$KN=($row["VoltageV"]*4.0-$KE*$row["MaxSpeed"])/$Rho0/$row["MaxSpeed"]/$row["MaxSpeed"];
		$NMax1=(-$KE+sqrt($KE*$KE+4*$AirDen*$KN*$row["VoltageV"]*4.0))/2/$AirDen/$KN;

		$MaxThrustKg1=$row["MaxThrustKg"]/1000.0;
		$TrueMaxThrustKg=$MaxThrustKg1*($AirDen/$Rho0)*($NMax1/$row["MaxSpeed"])*($NMax1/$row["MaxSpeed"]);
		$HoverThrust=$truHovThrust;
		$HovGama=$truHovThrust/$TrueMaxThrustKg;
		
		if($row["tKgiAp0"]<0.00001 && $row["tKgiAp1"]<0.00001){
			$HoverCurrent = $HovGama*$HovGama*($row["MaxCurrent"]*($AirDen/$Rho0)*($NMax1/$row["MaxSpeed"])*($NMax1/$row["MaxSpeed"])-0.6)+0.6;
		}else{
			$NHover0 = $NMax1*sqrt($HovGama);
			$NHover1 =sqrt($Rho0/$AirDen*$HovGama)*$NMax1;
			$HoverCurrent = $HoverThrust*$HoverThrust*$row["tKgiAp2"]+$HoverThrust*$row["tKgiAp1"]+$row["tKgiAp0"];
			$HoverCurrent=($KN*$NHover1*$NHover1-$KE*$NHover1)/($KN*$NHover0*$NHover0-$KE*$NHover0)*$HoverCurrent;
		}
		
		$HoverCurrent=$HoverCurrent*$NumMot+0.6;
		$hvA=$HoverCurrent;
			
			

			
			$minMAH=$inHovTime/60*$hvA*1000/0.9;
			$totalMaxI=$row["MaxCurrent"];//*$inAxesNum*$inSPropsNum*1.5/($minMAH/1000);
			
			$freeLoad=0.84*$inTotWei-$row["MassMotPropESC"]*$inAxesNum*$inSPropsNum*$armWeiSign;
			
			
			
			$maxMAH=$freeLoad*$PowDen/$row['VoltageV']/4.0*1000;
			
			$fineIndex=0;
			if($minMAH < $maxMAH*1.05){
				$temNum=$temNum+1;
				$fineIndex=1;
			}	
			$ChoseMAH=$minMAH;//+($maxMAH-$minMAH)*(1*$inCDsgnHv+0.5*$inCDsgnMv+0*$inCDsgnLd);
			
			$freeLoadFin=$freeLoad-$ChoseMAH/$PowDen*$row['VoltageV']*4/1000*0.9;
			

			
			if($freeLoadFin<0){
				$freeLoadFin=0;
				$ChoseMAH=$freeLoad*$PowDen/$row['VoltageV']/4*1000/0.9;
			}
			
			if($ChoseMAH<10000){
				$ChoseMAH=round($ChoseMAH/100,0)*100;
			}else{
				$ChoseMAH=round($ChoseMAH/1000,0)*1000;
			}
			
			$ChoseIC=(0.5+$row["MaxCurrent"]*$inAxesNum*$inSPropsNum)*3/$ChoseMAH*1000;
			
			if($ChoseIC < 10){$ChoseIC=10;}
			
			$ChoseIC=round($ChoseIC/5+0.499,0)*5;
			
			$ChoseBatt=$BattType." ".$row['VoltageV']."S-".($row['VoltageV']*3.7)."V-".$ChoseIC."C-".$ChoseMAH."mAh";
			
			$hvTimeFin=$ChoseMAH*0.9/1000/$hvA*60;
			
			
			$KV=$row['MotorKV'];
			$U=$row['VoltageV'];
			$PropSize=$row['PropDiaInch'];
			$Eff=$row['MaxThrustEff'];
			$Rmax=$PropSize*1.133*0.0254*1000/2;
			$theta=2*3.1415926/$inAxesNum;
			$Dframe=(1+1/sin($theta/2))*$Rmax*2-$PropSize*0.0254*1000;
			
			//$inCDsgnHv=$input[5];
			//$inCDsgnLd=$input[6];
			//$inCDsgnMv=$input[7];
			
			$TrusCoef=$Eff/10*(0*$inCDsgnMv+0.5*$inCDsgnLd+1*$inCDsgnHv)+$freeLoadFin/$inTotWei*20*(0.5*$inCDsgnMv+1*$inCDsgnLd+0.1*$inCDsgnHv)*5;
			$TrusCoef=$TrusCoef-5*$PropSize/10*(1*$inCDsgnMv+0.5*$inCDsgnLd+0.75*$inCDsgnHv)+$KV*(1*$inCDsgnMv)/1500*5;
			$TrusCoef=$TrusCoef-0.3*$U*(1*$inCDsgnMv+0*$inCDsgnLd-1*$inCDsgnHv)/20+0.9*($hvTimeFin-$inHovTime)/$inHovTime*10*(0*$inCDsgnMv+0.5*$inCDsgnLd+1*$inCDsgnHv)-2*$ChoseMAH/10000;
			$sqlArray[$i-1]['TrusCoef']=$TrusCoef;	
			//echo $row['MotorBrand'].", ".$row['MotorModel'].", ".$row['tKgiAp0'].", ".$row['VoltageV']."S, ".round($hvA,2).", ".round($minMAH,2).", ".$ChoseMAH.", ".round($totalMaxI,2).", ".$hvTimeFin."\n";			
			//echo print_r($row)."<br>";		
			//echo $row["tKgiAp2"];
			
			$hvTimeFin=round($hvTimeFin,1);
			$freeLoadFin=round($freeLoadFin,1);
			if($Dframe>1000){
				$Dframe=round($Dframe/100+0.499,0)*100;
			}else{
				$Dframe=round($Dframe/10+0.4999,0)*10;
			}
			$sqlArray[$i-1]['hvTimeFin']=$hvTimeFin;
			$sqlArray[$i-1]['freeLoadFin']=$freeLoadFin;
			$sqlArray[$i-1]['id']=$i-1;
			$sqlArray[$i-1]['ChoseBatt']=$ChoseBatt;	
			$sqlArray[$i-1]['Dframe']=$Dframe;	
			$sqlArray[$i-1]['TotWei']=$inTotWei;	
		}
		$warning="";

		if($temNum==0){
			$warning="33";
		}

		$data = array();
		foreach($sqlArray as $key => $value){
		    $data[$key] = $value['TrusCoef'];
		}       
		array_multisort($data, SORT_DESC, $sqlArray);

		$totalNum=count($sqlArray);
		if($totalNum>12){
			$totalNum=12;
		}
}else{
	
	$sql="select * from $databaseName where abs($HovTime-HTIMECOMP(MaxThrustKg,MotorKV,truCoef,MaxCurrent,MassMotPropESC,tKgiAp2,tKgiAp1,tKgiAp0,VoltageV,MaxSpeed,$AxisSign,$NumMot,$LoadWei,$HovGama,$WeiSign,$AirDen,$PowDen))/$HovTime <0.05*$searchCoeff order by (1.0*VoltageV/12-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC-PropDiaInch/20*0.4-0.5*MotorKV/1500/$hvThr) ASC limit 50";

	//echo $sql;
	$res1=$sqltool->execute_dql($sql);
	if(mysql_num_rows($res1)<=15){
		$sql="select * from $databaseName where abs($HovTime-HTIMECOMP(MaxThrustKg,MotorKV,truCoef,MaxCurrent,MassMotPropESC,tKgiAp2,tKgiAp1,tKgiAp0,VoltageV,MaxSpeed,$AxisSign,$NumMot,$LoadWei,$HovGama,$WeiSign,$AirDen,$PowDen))/$HovTime <0.15*$searchCoeff  order by (1.0*VoltageV/12-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC-PropDiaInch/20*0.4-0.5*MotorKV/1500/$hvThr) ASC limit 40";
		//echo $sql;
		$res1=$sqltool->execute_dql($sql);
		if(mysql_num_rows($res1)<=15){
			$sql="select * from $databaseName where abs($HovTime-HTIMECOMP(MaxThrustKg,MotorKV,truCoef,MaxCurrent,MassMotPropESC,tKgiAp2,tKgiAp1,tKgiAp0,VoltageV,MaxSpeed,$AxisSign,$NumMot,$LoadWei,$HovGama,$WeiSign,$AirDen,$PowDen))/$HovTime <0.25*$searchCoeff order by (1.0*VoltageV/12-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC-PropDiaInch/20*0.4-0.5*MotorKV/1500/$hvThr) ASC limit 30";
			//echo $sql;
			$res1=$sqltool->execute_dql($sql);		
		}
	}	
	echo ";";
	if(mysql_num_rows($res1)==0){
		exit('12;');
	}	
	
		$i=0;
		$sqlArray = array();
		$fineArrayIndex = array();
		
		while($row = mysql_fetch_array($res1))
		{
		  $i=$i+1;
		  $sqlArray[$i-1]=$row;
		 //echo $i." ".(abs($row['MaxThrustKg']-$sPropWeig)/$sPropWeig+$row['VoltageV']/20)." ".$row['MotorModel']." ".$row['VoltageV']." ".$row['MaxThrustEff'];
		 // echo "<br />";
		 //$sHvWeiKg0m=$hvThr*$rho0/$rho*$row["MaxThrustKg"]/1000;
		 
		 
		$Rho0=1.293;
		$KE=0.97*1/$row["MotorKV"];
		$KN=($row["VoltageV"]*4.0-$KE*$row["MaxSpeed"])/$Rho0/$row["MaxSpeed"]/$row["MaxSpeed"];
		$NMax1=(-$KE+sqrt($KE*$KE+4*$AirDen*$KN*$row["VoltageV"]*4.0))/2/$AirDen/$KN;

		$MaxThrustKg1=$row["MaxThrustKg"]/1000.0;
		$TrueMaxThrustKg=$MaxThrustKg1*($AirDen/$Rho0)*($NMax1/$row["MaxSpeed"])*($NMax1/$row["MaxSpeed"]);


		$HoverThrust=$TrueMaxThrustKg*$HovGama;
		if($AxisSign-1<0.00001){
			$PowerWeight=$row["MassMotPropESC"]*1.05*$NumMot;
			$TotalWeight=$HoverThrust*$NumMot*$row["truCoef"];
		}else{
			$PowerWeight=$row["MassMotPropESC"]*1.1*$NumMot;
			$TotalWeight=$HoverThrust*$NumMot*$row["truCoef"]*0.8;
		}

		$LoadWeight=$LoadWei;

		if(($WeiSign-1)<0.00001){
			$BatteryWeight=$TotalWeight*0.84-$PowerWeight-$LoadWeight;
		}else{
			$BatteryWeight=$TotalWeight-$PowerWeight-$LoadWeight;
		}


		if($row["tKgiAp0"]<0.00001 && $row["tKgiAp1"]<0.00001){
			$HoverCurrent = $HovGama*$HovGama*($row["MaxCurrent"]*($AirDen/$Rho0)*($NMax1/$row["MaxSpeed"])*($NMax1/$row["MaxSpeed"])-0.6)+0.6;
		}else{
			$NHover0 = $NMax1*sqrt($HovGama);
			$NHover1 =sqrt($Rho0/$AirDen*$HovGama)*$NMax1;
			$HoverCurrent = $HoverThrust*$HoverThrust*$row["tKgiAp2"]+$HoverThrust*$row["tKgiAp1"]+$row["tKgiAp0"];
			$HoverCurrent=($KN*$NHover1*$NHover1-$KE*$NHover1)/($KN*$NHover0*$NHover0-$KE*$NHover0)*$HoverCurrent;
		}

		$HoverCurrent=$HoverCurrent*$NumMot+0.6;

		$hvA=$HoverCurrent;

		$HoverTime=$BatteryWeight*$PowDen*0.9*60/$row["VoltageV"]/4.0/$hvA;
		 	
			$ChoseMAH=$HoverTime/60*$hvA*1000/0.9;
			
			if($ChoseMAH<10000){
				$ChoseMAH=round($ChoseMAH/100,0)*100;
			}else{
				$ChoseMAH=round($ChoseMAH/1000,0)*1000;
			}
			
			$ChoseIC=(0.5+$row["MaxCurrent"]*$inAxesNum*$inSPropsNum)*3/$ChoseMAH*1000;
			
			if($ChoseIC < 10){$ChoseIC=10;}
			
			$ChoseIC=round($ChoseIC/5+0.499,0)*5;
			
			$ChoseBatt=$BattType." ".$row['VoltageV']."S-".($row['VoltageV']*3.7)."V-".$ChoseIC."C-".$ChoseMAH."mAh";

			$BattWei=$ChoseMAH/1000*$row['VoltageV']*4.0/$PowDen;
				
			$PW=$PowerWeight;
			$TW=$TotalWeight;
			
			$RemWei=$TW*0.84-$PW-$BattWei;
			$freeLoadFin=$RemWei;
	
			$hvTimeFin=$ChoseMAH*0.9/1000/$hvA*60;
			
			
			$KV=$row['MotorKV'];
			$U=$row['VoltageV'];
			$PropSize=$row['PropDiaInch'];
			$Eff=$row['MaxThrustEff'];
			$Rmax=$PropSize*1.133*0.0254*1000/2;
			$theta=2*3.1415926/$inAxesNum;
			$Dframe=(1+1/sin($theta/2))*$Rmax*2-$PropSize*0.0254*1000;
			
			//$inCDsgnHv=$input[5];
			//$inCDsgnLd=$input[6];
			//$inCDsgnMv=$input[7];
			
			$TrusCoef=0.4*$Eff/10*(0*$inCDsgnMv+0.5*$inCDsgnLd+1*$inCDsgnHv)-13*$TotalWeight/$inTotWei*(0.5*$inCDsgnMv+1*$inCDsgnLd+0.1*$inCDsgnHv)+3*$freeLoadFin/$inTotWei*2*(0.5*$inCDsgnMv+1*$inCDsgnLd+0.1*$inCDsgnHv);
			$TrusCoef=$TrusCoef-2*$PropSize/10*(1*$inCDsgnMv+0.5*$inCDsgnLd+0.75*$inCDsgnHv)+$KV*(1*$inCDsgnMv)/1500*5;
			$TrusCoef=$TrusCoef-5*$U*(0.5*$inCDsgnMv+0.5*$inCDsgnLd-0.5*$inCDsgnHv)/20+0.1*($hvTimeFin-$inHovTime)/$inHovTime*10*(0*$inCDsgnMv+0.5*$inCDsgnLd+1*$inCDsgnHv)-1.5*$ChoseMAH/10000;
			$sqlArray[$i-1]['TrusCoef']=$TrusCoef;	
			//echo $row['MotorBrand'].", ".$row['MotorModel'].", ".$row['tKgiAp0'].", ".$row['VoltageV']."S, ".round($hvA,2).", ".round($minMAH,2).", ".$ChoseMAH.", ".round($totalMaxI,2).", ".$hvTimeFin."\n";			
			//echo print_r($row)."<br>";		
			//echo $row["tKgiAp2"];
			
			$hvTimeFin=round($hvTimeFin,1);
			$freeLoadFin=round($freeLoadFin,1);
			if($Dframe>1000){
				$Dframe=round($Dframe/100+0.499,0)*100;
			}else{
				$Dframe=round($Dframe/10+0.4999,0)*10;
			}
			$TW=round($TotalWeight,2);
			
			$sqlArray[$i-1]['hvTimeFin']=$hvTimeFin;
			$sqlArray[$i-1]['freeLoadFin']=$freeLoadFin;
			$sqlArray[$i-1]['id']=$i-1;
			$sqlArray[$i-1]['ChoseBatt']=$ChoseBatt;	
			$sqlArray[$i-1]['Dframe']=$Dframe;
			$sqlArray[$i-1]['TotWei']=$TW;	
		}
		$warning="";


		$data = array();
		foreach($sqlArray as $key => $value){
		    $data[$key] = $value['TrusCoef'];
		}       
		array_multisort($data, SORT_DESC, $sqlArray);

		$totalNum=count($sqlArray);
		if($totalNum>12){
			$totalNum=12;
		}	
	
	
}



$outResults="";
for($i=0;$i < $totalNum;$i++){
	$outResults=$outResults.$sqlArray[$i]['MotorBrand']." ".$sqlArray[$i]['MotorModel'].",".$sqlArray[$i]['RecESC'].",".$sqlArray[$i]['PropModel'].",".$sqlArray[$i]['ChoseBatt'].",".$sqlArray[$i]['Dframe']."mm,".$sqlArray[$i]['hvTimeFin']."min.,".$sqlArray[$i]['freeLoadFin']."kg,".$sqlArray[$i]['TotWei']."kg";
	if($i!=$totalNum-1){
		$outResults=$outResults.";";
	}
}
echo ";".$warning.";".$outResults;


//foreach($sqlArray as $key => $value){
//    echo $value['id'].", ".$value['TrusCoef']."\n";
//}    

//echo count($sqlArray);

//echo  $sqlArray[0]['MotorModel'];

?>