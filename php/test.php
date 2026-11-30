<?php

require_once "mysql.class.php";
$conn=mysql_connect('localhost',"root","");
if(!$conn){
			exit('7;');
}

$sqltool=new sqltool();

$sWeigKg=0.8;



$sPropWeig=$sWeigKg*1000;

$sql="select * from ReModel where abs(MaxThrustKg-$sPropWeig)/$sPropWeig < 0.05 order by (1.5*VoltageV/12+2*abs(MaxThrustKg-$sPropWeig)/$sPropWeig-0.55*MaxThrustEff*truCoef/10+1.3*MassMotPropESC) ASC limit 20";
echo $sql."<br>";
//echo $sql;
$res1=$sqltool->execute_dql($sql);
if(mysql_num_rows($res1)<=8){
	$sql="select * from ReModel where abs(MaxThrustKg-$sPropWeig)/$sPropWeig < 0.1 order by abs(MaxThrustKg-$sPropWeig) ASC limit 20";
	//echo $sql;
	$res1=$sqltool->execute_dql($sql);
	if(mysql_num_rows($res1)<=8){
		$sql="select * from ReModel where abs(MaxThrustKg-$sPropWeig)/$sPropWeig < 0.15 order by abs(MaxThrustKg-$sPropWeig) ASC limit 20";
		//echo $sql;
		$res1=$sqltool->execute_dql($sql);		
	}
}

$i=0;
$sqlArray = array();
while($row = mysql_fetch_array($res1))
{
  $i=$i+1;
  $sqlArray[$i-1]=$row;
  echo $i." ".(abs($row['MaxThrustKg']-$sPropWeig)/$sPropWeig+$row['VoltageV']/20)." ".$row['MotorModel']." ".$row['VoltageV']." ".$row['MaxThrustEff'];
  echo "<br />";
}

echo  $sqlArray[0]['MotorModel'];

?>