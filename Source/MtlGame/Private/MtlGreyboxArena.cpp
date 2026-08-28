#include "MtlGreyboxArena.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "MtlPhysicalMaterials.h"
#include "UObject/ConstructorHelpers.h"

AMtlGreyboxArena::AMtlGreyboxArena()
{
	PrimaryActorTick.bCanEverTick = false;

	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	UStaticMesh* Cube = CubeMesh.Succeeded() ? CubeMesh.Object : nullptr;

	AsphaltMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Asphalt"));
	AsphaltMesh->SetupAttachment(Root);
	AsphaltMesh->SetRelativeLocation(FVector(0.f, 0.f, -10.f));
	AsphaltMesh->SetRelativeScale3D(FVector(40.f, 16.f, 0.2f));
	AsphaltMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	AsphaltMesh->SetCollisionProfileName(TEXT("BlockAll"));
	if (Cube)
	{
		AsphaltMesh->SetStaticMesh(Cube);
	}

	IceMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ice"));
	IceMesh->SetupAttachment(Root);
	IceMesh->SetRelativeLocation(FVector(4000.f, 0.f, -10.f));
	IceMesh->SetRelativeScale3D(FVector(40.f, 16.f, 0.2f));
	IceMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	IceMesh->SetCollisionProfileName(TEXT("BlockAll"));
	if (Cube)
	{
		IceMesh->SetStaticMesh(Cube);
	}

	SnowbankMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Snowbank"));
	SnowbankMesh->SetupAttachment(Root);
	SnowbankMesh->SetRelativeLocation(FVector(8000.f, 0.f, -10.f));
	SnowbankMesh->SetRelativeScale3D(FVector(20.f, 16.f, 0.4f));
	SnowbankMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	SnowbankMesh->SetCollisionProfileName(TEXT("BlockAll"));
	if (Cube)
	{
		SnowbankMesh->SetStaticMesh(Cube);
	}
}

void AMtlGreyboxArena::BeginPlay()
{
	Super::BeginPlay();

	if (AsphaltMesh)
	{
		AsphaltMesh->SetPhysMaterialOverride(NewObject<UMtlPhysMatAsphalt>(this, TEXT("PhysMat_Asphalt")));
	}
	if (IceMesh)
	{
		IceMesh->SetPhysMaterialOverride(NewObject<UMtlPhysMatIce>(this, TEXT("PhysMat_Ice")));
	}
	if (SnowbankMesh)
	{
		SnowbankMesh->SetPhysMaterialOverride(NewObject<UMtlPhysMatSnowbank>(this, TEXT("PhysMat_Snowbank")));
	}
}

FTransform AMtlGreyboxArena::GetPlayerSpawnTransform() const
{
	const FVector Location = GetActorTransform().TransformPosition(FVector(-1600.f, 0.f, 120.f));
	return FTransform(GetActorRotation(), Location);
}
