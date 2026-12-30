// Uno R3. D8 = PB0. Decode NEC falling edges, including NEC short repeats.
volatile uint32_t received;
volatile bool availableKey,repeatKey;
void edge(uint32_t now) {
static uint32_t prev, bits;
static byte count=32;
uint32_t gap=now-prev;
prev=now;
if(gap>=10400 && gap<=11900 && count==32) {
repeatKey=true;
return;
}
if(gap>=12500 && gap<=14500) {
bits=0;
count=0;
return;
}
if(count>=32) return;
if(gap>=1800 && gap<=2700) bits|=1UL<<count;
else if(gap<800 || gap>1500) {
count=32;
return;
}
if(++count==32 && byte((bits>>16)^(bits>>24))==255) {
received=bits;
repeatKey=false;
availableKey=true;
}
}
ISR(PCINT0_vect) {
if(!(PINB&1)) edge(micros());
}

// 135 degrees from center, nominal 2048 wave steps per turn.
const int limit=768;
int polarity=1;
char held=0;
uint32_t lastFrame,previous;
bool hasPrevious=false;
const char actions[]="LRHPS";
// Previous, Next, 0, Play/Pause and FUNC/STOP in NEC wire order.
uint32_t keys[5]={0xBB44FF00UL,0xBC43FF00UL,0xE916FF00UL,0xBF40FF00UL,0xB847FF00UL};
uint32_t pending[5];
uint32_t heartbeat,lastStep,lastRead;
int learned=5,pos=0,target=0,phase=0,dir=1;
bool online=false,armed=false,homed=false,sweep=false,learning=false;
int distance=-1;
void off() {
for(int p=2;p<=5;p++) digitalWrite(p,LOW);
}
void stopMotion() {
held=0;
sweep=false;
target=pos;
off();
}
void cancelLearning() {
learning=false;
learned=5;
}
void resetSession() {
stopMotion();
cancelLearning();
armed=homed=online=false;
pos=target=0;
}
void report() {
Serial.print("SCAN ");
Serial.print(learning?'K':!armed?'T':!homed?'A':sweep?'S':'M');
Serial.print(' ');
Serial.print(learned);
Serial.print(' ');
Serial.print(homed?pos:0);
Serial.print(' ');
Serial.print(distance);
Serial.print(' ');
Serial.print(5); // original protocol range index for ±135 degrees
Serial.print(' ');
Serial.println(polarity);
}
void command(char c) {
if(c=='!') {resetSession();return;}
if(c=='?') {
heartbeat=millis();
online=true;
return;
}
if(!online) return;
if(c=='S') {
stopMotion();
cancelLearning();
} else if(c=='Z') {
stopMotion();
cancelLearning();
armed=homed=false;
pos=target=0;
} else if(c=='K') {
stopMotion();
learned=0;
learning=true;
} else if(learning) return;
else if(c=='A' && !armed) {
armed=true;
} else if(!armed) return;
else if(c=='V' && !homed && pos==target) {
polarity=-polarity;
held=0;
} else if(c=='H' && !homed && target==pos) {
held=0;
pos=target=-limit;
homed=true;
dir=1;
} else if(c=='P' && homed) {
held=0;
if(sweep) stopMotion();
else {
sweep=true;
dir=pos>=limit?-1:pos<=-limit?1:dir;
target=dir*limit;
}
} else if(c=='L'||c=='R') {
if(sweep) stopMotion();
if(target!=pos) return;
int delta=(c=='L'?-6:6);
// Until aligned there is no absolute angle. Rebase every jog to
// prevent counter overflow without limiting the operator's travel.
if(!homed) pos=0;
target=homed?constrain(pos+delta,-limit,limit):delta;
}
}
// A repeat can extend only a recent direction press. Never repeat Play or Home.
void remote(uint32_t code,bool repeat) {
uint32_t now=millis();
if(!online) return;
if(repeat || (hasPrevious && code==previous && now-lastFrame<170)) {
if(held && now-lastFrame<190) {
lastFrame=now;
command(held);
}
if(!repeat) lastFrame=now;
return;
}
held=0;
previous=code;
hasPrevious=true;
lastFrame=now;
for(int i=0;i<learned;i++) {
if((learning?pending[i]:keys[i])!=code) continue;
char action=actions[i];
Serial.print("KEY ");
Serial.println(action);
if(!learning && learned==5 && armed) {
command(action);
if(action=='L'||action=='R') held=action;
}
return;
}
if(learning) {
pending[learned++]=code;
if(learned==5) {
for(int i=0;i<5;i++) keys[i]=pending[i];
learning=false;
}
} else Serial.println("KEY ?");
}
void stepMotor() {
if(!armed || pos==target || millis()-lastStep<10) return;
lastStep=millis();
int delta=target>pos?1:-1;
phase=(phase+polarity*delta+4)%4;
off();
digitalWrite(2+phase,HIGH);
pos+=delta;
if(pos==target) {
if(sweep) {
dir=-dir;
target=dir*limit;
} else off();
}
}
void setup() {
Serial.begin(9600);
for(int p=2;p<=5;p++) pinMode(p,OUTPUT);
off();
pinMode(9,OUTPUT);
pinMode(10,INPUT);
pinMode(8,INPUT);
PCMSK0=1;
PCICR|=1;
}
void loop() {
if(online && millis()-heartbeat>1800) resetSession();
while(Serial.available()) {
char c=Serial.read();
if(c!='?') held=0;
command(c);
}
if(availableKey || repeatKey) {
noInterrupts();
uint32_t code=received;
bool repeat=!availableKey;
availableKey=repeatKey=false;
interrupts();
remote(code,repeat);
}
stepMotor();
if(online && millis()-lastRead>=85) {
lastRead=millis();
digitalWrite(9,HIGH);
delayMicroseconds(10);
digitalWrite(9,LOW);
unsigned long us=pulseIn(10,HIGH,24000);
distance=us?int(us/58):-1;
report();
}
}
